"""Reusable local diagram session; UI thread owns browser, model worker owns API.
No normal user desktop, file picker, DOM, hidden graph or remote account input.
"""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass,field
from pathlib import Path
import copy,hashlib,io,json,os,re,threading,time
from PIL import Image
from diagram30_lab.host import BoardHost,ROOT
from diagram31_lab.vision import GraphObserver
from diagram31_lab.run import prompt,parse,visible
from sheet_lab.api_runtime import ApiRuntime
from .contracts import ContractError,require,safe_goal,validate_operations
from .ledger import TicketLedger,now
from .executor import LiveGraphExecutor
PUBLIC_DEFAULT='configured local Max model'
DEMO=ROOT/'docs/diagram32/demo'
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def read(f):return json.loads(Path(f).read_bytes())
def hidden_public(text):
    require(isinstance(text,str) and re.fullmatch(r'[A-Za-z0-9 ._()+-]{1,80}',text) and not text.lower().startswith('sk-'),'Use a short public model display label, never credentials/URL')
    return text

@dataclass(frozen=True)
class ModelConfig:
    base: str=field(repr=False)
    model: str=field(repr=False)
    key: str=field(repr=False)
    public_name: str=PUBLIC_DEFAULT
    max_calls: int=4
    timeout_seconds: int=110
    def __post_init__(self):
        hidden_public(self.public_name);require(type(self.max_calls)==int and 1<=self.max_calls<=12,'Model request cap must be 1 to 12')
        require(type(self.timeout_seconds)==int and 5<=self.timeout_seconds<=110,'Timeout must be 5 to 110 seconds')
        # ApiRuntime enforces only explicit loopback HTTP; constructor performs no request.
        ApiRuntime(self.base,self.model,self.key,self.public_name,effort='max')
    @classmethod
    def from_env(cls,max_calls=4):
        return cls(os.environ.get('FOVEA_API_BASE',''),os.environ.get('FOVEA_API_MODEL',''),os.environ.get('FOVEA_API_KEY',''),os.environ.get('FOVEA_PUBLIC_MODEL',PUBLIC_DEFAULT),max_calls)

class DiagramSession:
    """Owns one fresh, isolated, bounded native edit session.
    Methods called from UI or developer thread; native input runs on its own worker.
    In-flight admitted UI macros are atomic: later correction/cancel invalidates
    all not-yet-admitted input, never leaves a physical mouse drag down.
    """
    def __init__(self,out,starter=None,goal=None,model_config=None,max_actions=24,lease_seconds=120,panel_heartbeat_seconds=None):
        require(__debug__,'Do not use Python -O: the native visual verifier requires assertions enabled')
        require(type(max_actions)==int and 1<=max_actions<=64,'Max actions must be 1 to 64')
        require(type(lease_seconds) in (int,float) and 10<=lease_seconds<=600,'Ticket lease must be 10 to 600 seconds')
        self.out=Path(out).resolve();self.out.mkdir(parents=True,exist_ok=False);self.demo=read(DEMO/'contracts.json') if starter is None else None
        self.starter=(DEMO/'starter.drawio' if starter is None else Path(starter).resolve())
        require(self.starter.is_file() and self.starter.suffix.lower()=='.drawio' and 0<self.starter.stat().st_size<=2*1024**2,'Supply one trusted .drawio starter, at most 2MiB')
        self.starter_digest=sha(self.starter)
        self.ledger=TicketLedger(goal or (self.demo['initial']['userRequest'] if self.demo else 'Describe the desired edits.'),lease_seconds,max_actions)
        self.config=model_config;self._lock=threading.RLock();self.wake=threading.Event();self.worker=None;self.closed=False;self.closing=False;self.status='starting';self.error=None
        self.scene=None;self.frame=None;self.frame_id=0;self.frame_receipt=None;self.edits=[];self.model_calls=[];self.model_events=[];self.model_desired=None;self.model_inflight=None;self.model_state='offline_manual' if model_config is None else 'opt_in_idle';self.actual_model_calls=0;self.failed_model_versions=set();self.export_requested=False;self.latest_export=None;self.export_count=0;self.external_blocked=0
        self.heartbeat_limit=int(panel_heartbeat_seconds*1e9) if panel_heartbeat_seconds else None;self.last_heartbeat=None;self.heartbeat_revoked=False
        self.created=now()
        # Initial offline example is visible, expressly not AI. Never auto-authorize.
        if self.demo:
            self.ledger.propose([r['operation'] for r in self.demo['initial']['operations']],self.ledger.version,origin='fixture_supplied')
    def start(self):
        with self._lock:
            require(self.worker is None,'Session already started')
            self.worker=threading.Thread(target=self._loop,name='foveafinch-native-editor',daemon=False);self.worker.start()
        return self
    def heartbeat(self):
        with self._lock:self.last_heartbeat=now();self.heartbeat_revoked=False
    def wait_ready(self,timeout=25):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            s=self.snapshot()
            if s['status']=='ready':return s
            if s['status'] in ('error','closed'):raise ContractError(s.get('error') or 'Session not ready')
            time.sleep(.05)
        raise TimeoutError('Local editor did not become ready')
    def _ready(self):
        require(self.status=='ready' and not self.closing,'Local editor is not ready')
    def snapshot(self):
        l=self.ledger.snapshot()
        with self._lock:
            model_summary=[{k:c[k] for k in ('version','actualStartedNs','actualCompletedNs','elapsedMs','publicModel','finish','usage','disposition','reasoningReturned','requestedEffort','requestedMaxCompletion','verifiedActionRequestOverlap','actualRequestMade') if k in c} for c in self.model_calls[-12:]]
            return l|{'status':self.status,'error':self.error,'frameId':self.frame_id,'frameReceiptNs':self.frame_receipt,'scene':copy.deepcopy(self.scene),'demo':copy.deepcopy(self.demo),'modelMode':'offline_manual' if self.config is None else 'opt_in_model','modelState':self.model_state,'modelPending':(copy.deepcopy(self.model_inflight)|{'pendingAgeMs':round((now()-self.model_inflight['queuedNs'])/1e6,3)}) if self.model_inflight else None,'actualModelCalls':self.actual_model_calls,'modelCallCap':self.config.max_calls if self.config else 0,'actualModelHistory':model_summary,'modelEvents':copy.deepcopy(self.model_events[-15:]),'recentEdits':[{'ticketId':e.get('ticketId'),'operation':e.get('operation',e.get('command')),'ok':e.get('ok',False),'reason':e.get('reason'),'actualElapsedMs':e.get('actualElapsedMs'),'actualAdmissionNs':e.get('actualAdmissionNs'),'actualFirstInputNs':e.get('actualFirstInputNs'),'actualCompletedNs':e.get('actualCompletedNs'),'graphVerification':e.get('graphVerification'),'undoSent':e.get('undoSent',False)} for e in self.edits[-24:]],'latestExport':copy.deepcopy(self.latest_export),'exportPending':self.export_requested,'externalBrowserRequestsBlocked':self.external_blocked,'actualNativeSharedDesktopInput':0,'wallMs':round((now()-self.created)/1e6,3)}
    def screenshot(self):
        with self._lock:return self.frame
    def latest_export_file(self):
        with self._lock:
            if not self.latest_export:return None
            f=self.out/self.latest_export['file'];return f if f.is_file() and sha(f)==self.latest_export['sha256'] else None
    def prepare(self,operations,version,origin='manual_supplied'):
        self._ready();require(origin in ('manual_supplied','fixture_supplied'),'Only explicit user or fixture operations use manual input')
        result=self.ledger.propose(operations,version,origin);self.wake.set();return result
    def authorize(self,proposal_id,version):
        self._ready();ids=self.ledger.authorize(proposal_id,version);self.wake.set();return ids
    def run(self,step=False):
        self._ready();self.ledger.start(step);self.wake.set()
    def pause(self):
        result=self.ledger.pause();self.wake.set();return result
    def cancel(self):
        result=self.ledger.cancel()
        with self._lock:self.model_desired=None
        self.wake.set();return result
    def revise(self,goal,retain_ids,version,run_retained=True,ask_model=False):
        self._ready();require(type(run_retained)==bool and type(ask_model)==bool,'Explicit boolean controls required')
        if ask_model:require(self.config is not None and self.model_state!='model_disabled_until_restart','Offline or disabled model mode cannot ask a model')
        with self.ledger.lock:
            require(self.ledger.version==version,'Stale revision; refresh current scope')
            event=self.ledger.revise(goal,retain_ids,run_retained)
        with self._lock:
            self.model_desired=None
            if ask_model:self.model_desired={'version':event['version'],'requestedNs':now(),'goal':safe_goal(goal)}
        self.wake.set();return event
    def request_model(self,version):
        self._ready();require(self.config is not None,'Offline mode: no model request allowed')
        s=self.ledger.snapshot();require(version==s['version'] and not s['cancelled'] and not s['halted'],'Stale or cancelled current scope')
        require(not s['inflight'] and not s['checking'] and all(q['origin']=='explicit_user_retention' for q in s['pending']),'Revise the active plan before asking for a new model proposal')
        with self._lock:
            require(self.actual_model_calls<self.config.max_calls,'Configured model request cap exhausted')
            require(self.model_state!='model_disabled_until_restart' and version not in self.failed_model_versions,'Failed request is not repeated in this scope; revise explicitly or restart')
            require(not self.model_desired and (not self.model_inflight or self.model_inflight['version']!=version),'A request for this version is already pending')
            self.model_desired={'version':version,'requestedNs':now(),'goal':s['goal']}
        self.wake.set()
    def export(self):
        self._ready();self.ledger.pause()
        with self._lock:require(not self.export_requested,'Export is already pending');self.export_requested=True
        self.wake.set()
    def close(self,wait=True):
        with self._lock:
            if not self.closing:self.closing=True
            self.model_desired=None
        self.ledger.cancel();self.wake.set()
        if wait and self.worker and self.worker is not threading.current_thread():self.worker.join((self.config.timeout_seconds if self.config else 0)+30)
        return self.closed
    def _publish(self,s,rgb):
        b=io.BytesIO();Image.fromarray(rgb).save(b,format='PNG')
        with self._lock:self.scene=copy.deepcopy(s);self.frame=b.getvalue();self.frame_id+=1;self.frame_receipt=s.get('actualReceiptNs',now())
    def _persist(self):
        with self.ledger.lock:events=copy.deepcopy(self.ledger.events);tickets=copy.deepcopy(list(self.ledger.tickets.values()))
        with self._lock:
            payload={'schema':'foveafinch-sdk-local-session-v1','starterSha256':self.starter_digest,'demoProvenance':self.demo['provenance'] if self.demo else None,'modelMode':'configured_opt_in' if self.config else 'offline_manual','modelCostsKnown':False,'actualNativeSharedDesktopInput':0,'status':self.status,'actualModelCalls':self.actual_model_calls,'events':events,'tickets':tickets,'edits':self.edits,'modelCalls':self.model_calls,'modelEvents':self.model_events,'latestNativeExport':self.latest_export,'externalBrowserRequestsBlocked':self.external_blocked,'actualCloseCompleted':self.closed}
            temp=self.out/'session-log.json.tmp';temp.write_text(json.dumps(payload,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8');temp.replace(self.out/'session-log.json')
    def _planner(self,rt,task,scene,done_edits,pending,ticket_start):
        # Executed in the one API-only worker; no GUI object or native XML here.
        # Identity check occurs once per session, not a generation request.
        if not getattr(rt,'_sdk_identified',False):
            ident=rt.identify()
            if ident.get('listedExactRequestedModel') is not True:return {'version':task['version'],'finish':'exact_model_unavailable','identification':ident,'actualRequestMade':False,'actualCompletedNs':now()}
            rt._sdk_identified=True
        user={'currentUserRequest':task['goal'],'currentGoalVersion':task['version'],'alreadyVerifiedOperations':done_edits,'pendingStableOperations':pending,'observation':visible(scene)}
        st=now();ticket_start.set()
        r=rt.infer(prompt('layered_contract'),json.dumps(user,ensure_ascii=False),timeout=self.config.timeout_seconds,max_tokens=16384)
        return {'version':task['version'],'proposalIdAtRequest':task.get('proposalIdAtRequest'),'actualRequestMade':True,'actualStartedNs':st,'actualCompletedNs':now(),'elapsedMs':r['elapsedMs'],'publicModel':r['publicModel'],'finish':r['finish'],'usage':r['usage'],'reasoningReturned':r.get('reasoningReturned',False),'requestedEffort':r['requestedEffort'],'requestedMaxCompletion':r['requestedMaxCompletion'],'response':r,'actualVisibleObservationSha256':scene['actualRgbSha256']}
    def _process_result(self,r,rt):
        # Reply is advisory; never authorize here, especially a stale version.
        s=self.ledger.snapshot();current=(r['version']==s['version'] and not s['cancelled'] and not s['halted'] and not self.closing)
        with self._lock:self.actual_model_calls=rt.calls
        if not current:r['disposition']='stale_discarded'
        elif r['finish']=='transport_error':r['disposition']='transport_failure_no_retry'
        elif r['finish']=='exact_model_unavailable':r['disposition']='model_unavailable'
        elif r.get('proposalIdAtRequest')!=(s['proposal']['id'] if s['proposal'] else None):r['disposition']='superseded_by_user_proposal_or_authorization'
        else:
            try:
                ops=parse(r['response']['raw'],8)
                if not ops:r['disposition']='empty_no_action'
                else:
                    ops=validate_operations(ops);self.ledger.propose(ops,r['version'],'configured_model_proposal');r['disposition']='awaiting_explicit_user_authorization'
            except (ContractError,ValueError,AssertionError,KeyError,IndexError):r['disposition']='invalid_or_stale_typed_proposal'
        # Only timestamps for verified already-admitted UI mutations count as overlap.
        overlap=[]
        if r.get('actualRequestMade'):
            with self._lock:
                for q in self.edits:
                    a=q.get('actualFirstInputNs');b=q.get('actualCompletedNs')
                    if a and b and q.get('ok') and r['actualStartedNs']<=a<r['actualCompletedNs']:
                        overlap.append({'ticketId':q.get('ticketId'),'actualOverlapMs':max(0,min(b,r['actualCompletedNs'])-a)/1e6})
                r['verifiedActionRequestOverlap']=overlap
        with self._lock:
            self.model_calls.append(r);self.model_inflight=None;self.model_state=r['disposition']
            if r['disposition'] in ('transport_failure_no_retry','model_unavailable'):
                self.failed_model_versions.add(r['version']);self.model_desired=None
                # no automatic retry; explicit future user request only for
                # a new version. Treat authentication/rate limits as disabled.
                rs=r.get('response',{});code=rs.get('httpStatus')
                if code in (401,403,429):self.model_state='model_disabled_until_restart'
                self.model_events.append({'kind':'actual_request_ended','version':r['version'],'disposition':r['disposition'],'actualNs':now()})
    def _save(self,h,v):
        self.export_count+=1;name=f'export-{self.export_count:02d}.drawio';p=self.out/name
        # Existing verified normal Save route for first export. Save As is
        # explicitly user-requested on later exports using the visible dialog.
        if self.export_count==1:x=h.save_native(p,v)
        else:
            h.key('Control+Shift+s');h.wait(380);rgb=h.frame();q=v.label(rgb,[906,534,978,565]);tag=v.label(rgb,[545,417,612,448]);require(q['label'].casefold() in ('save','ok') and q['confidence']>=.68 and 'save' in tag['label'].casefold(),'Visible Save As dialog unavailable')
            h.click(795,432);h.key('Control+a');h.page.keyboard.type(name)
            with h.page.expect_download(timeout=6000) as dl:h.click(941,550)
            dl.value.save_as(p);require(p.is_file() and p.stat().st_size>200,'Native save absent');x={'saved':True,'bytes':p.stat().st_size,'sha256':sha(p),'ordinaryUiSave':True}
        with self._lock:self.latest_export=x|{'file':name,'actualSavedNs':now()};self.error=None
    def _loop(self):
        h=None;v=None;e=None;rt=None;pool=None;future=None;last_persist=0
        try:
            h=BoardHost();v=GraphObserver()
            try:from .connector_evidence import verify_selected_add
            except ImportError:verify_selected_add=None
            e=LiveGraphExecutor(h,v,self.out,self.ledger,self._publish,verify_selected_add)
            h.launch(self.starter)
            # Bounded actual visual readiness, no hidden app or DOM query.
            for i in range(9):
                try:
                    a,_=e.observe(self.out/'initial.png' if i==8 else None)
                    if a['allVisibleLabelsUniqueReadable']:break
                except (AssertionError,RuntimeError,ValueError):pass
                h.wait(420)
            else:raise ContractError('Visible page/cards not readable; verified local diagram session cannot act')
            e.observe(self.out/'initial.png')
            if self.config:
                rt=ApiRuntime(self.config.base,self.config.model,self.config.key,self.config.public_name,effort='max');pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix='foveafinch-model')
            with self._lock:self.status='ready'
            self._persist()
            while True:
                if future and future.done():
                    try:r=future.result();self._process_result(r,rt)
                    except Exception:
                        with self._lock:self.actual_model_calls=rt.calls;self.model_inflight=None;self.model_desired=None;self.model_state='model_worker_failure_no_retry'
                    future=None;self._persist()
                with self._lock:
                    closing=self.closing;heartbeat=self.last_heartbeat;desired=copy.deepcopy(self.model_desired);inflight=self.model_inflight
                    hb_expired=bool(self.heartbeat_limit and heartbeat is not None and now()-heartbeat>self.heartbeat_limit and not self.heartbeat_revoked)
                if hb_expired:
                    st=self.ledger.snapshot()
                    if st['pending'] or st['checking'] or st['inflight'] or desired or inflight:
                        self.ledger.cancel()
                        with self._lock:self.heartbeat_revoked=True;self.model_desired=None;self.model_events.append({'kind':'panel_heartbeat_revoked','actualNs':now()})
                if closing:
                    # An admitted primitive is finished on this same thread.
                    # Wait at most the configured request bound, never use it.
                    if not future:break
                    self.wake.wait(.05);self.wake.clear();continue
                if desired and not future and self.config:
                    s=self.ledger.snapshot()
                    with self._lock:
                        if self.model_desired and self.model_desired['version']==desired['version']:
                            self.model_desired=None
                        scene=copy.deepcopy(self.scene)
                    if desired['version']==s['version'] and not s['cancelled'] and not s['halted'] and rt.calls<self.config.max_calls and self.model_state!='model_disabled_until_restart':
                        desired['proposalIdAtRequest']=s['proposal']['id'] if s['proposal'] else None
                        stable=[q['operation'] for q in s['pending'] if q['origin']=='explicit_user_retention'];done=[x['operation'] for x in self.edits if x.get('ok')];evt=threading.Event()
                        with self._lock:self.model_inflight={'version':desired['version'],'queuedNs':now(),'publicModel':self.config.public_name};self.model_state='actual_request_pending';self.model_events.append({'kind':'user_requested_model_proposal','version':desired['version'],'actualNs':now()})
                        future=pool.submit(self._planner,rt,desired,scene,done,stable,evt)
                with self._lock:export=self.export_requested
                if export:
                    # Export bypasses no policy; pause prevents new operation
                    # admissions, ordinary Save is artifact collection only.
                    try:self._save(h,v);e.observe()
                    except Exception as ex:
                        with self._lock:self.error='Native export unavailable: '+(str(ex)[:130] if isinstance(ex,ContractError) else type(ex).__name__)
                    finally:
                        with self._lock:self.export_requested=False
                    self._persist()
                q=self.ledger.dispatch()
                if q:
                    try:
                        r=e.execute_ticket(q)
                    except Exception as ex:
                        r={'ticketId':q['id'],'operation':q['operation'],'ok':False,'reason':type(ex).__name__,'haltedUnverifiedPhysicalChange':True,'actualCompletedNs':now()}
                    r['ticketId']=q['id'];r['ticketVersion']=q['version'];r['origin']=q['origin'];r['retainedFrom']=q['olderTicketId']
                    self.ledger.finish(q['id'],r)
                    with self._lock:self.edits.append(r);self.external_blocked=h.blocked
                    self._persist();continue
                # No action. Actual screenshots update after each observable
                # edit; static isolated page need not be continuously recaptured.
                self.wake.wait(.07);self.wake.clear()
        except Exception as ex:
            with self._lock:self.status='error';self.error=str(ex)[:200] if isinstance(ex,ContractError) else type(ex).__name__
            self.ledger.cancel()
        finally:
            if future:
                try:self._process_result(future.result(timeout=(self.config.timeout_seconds if self.config else 0)+8),rt)
                except Exception:pass
            if pool:pool.shutdown(wait=True)
            if h:
                try:
                    with self._lock:self.external_blocked=h.blocked
                    h.close()
                except Exception:pass
            with self._lock:
                self.closed=True
                if self.status!='error':self.status='closed'
            try:self._persist()
            except Exception:pass
    def __enter__(self):self.start();self.wait_ready();return self
    def __exit__(self,*exc):self.close()
