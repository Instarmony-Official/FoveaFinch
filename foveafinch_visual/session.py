"""General supervised visual session. App thread owns all UI; separate text planner.
Explicit target selection, proposal review, current proof, atomic revision/cancel.
"""
import threading,time,queue,copy,json,io,hashlib,os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,Future
from PIL import Image
from foveafinch_sdk.ledger import TicketLedger
from foveafinch_sdk.contracts import ContractError,require,safe_goal,canonical
from foveafinch_sdk.model_config import ModelConfig
from sheet_lab.api_runtime import ApiRuntime
from .contracts import validate_operations,scope_check
from .anchors import Anchors,now,ms,digest
from .app import App
from .executor import Executor
PROMPT="""You are a careful user-supervised visual local editor. Use ONLY the developer-confirmed visible target IDs, labels and permitted capabilities, actual current visible target metadata, current user goal and verified/retained effects. No app DOM, file, native graph, hidden state or screen image. Every operation is a proposal for explicit developer authorization. Plan all required bounded operations (maximum eight), preserving unrelated content. Respect the user's specified first effect and current revision. AlreadyVerifiedOperations are completed, pendingStableOperations are exact previously proposed currently authorized work already queued; do not duplicate either. A target ID remains the same if a verified rename updated its visible label. Only use allowed capability for its target. Supported operation object forms: {"op":"rename","target":"id","newLabel":"short plain label"}, {"op":"bold","target":"id","bold":true}, {"op":"mark","target":"id","color":"red" or "green"}, {"op":"drag","target":"id","destination":"explicit approved blank id"}, {"op":"click","target":"id"}, {"op":"hold","target":"id"}. Red and green are the native pure colors. Follow the user's explicit current instructions, do not invent edits, don't perform a superseded/forbidden action. Think fully with max effort. Return ONLY valid JSON {"operations":[...]} with no other keys or prose. Empty block if no remaining action is needed."""
class VisualSession:
    def __init__(self,out,app,starter,goal='Choose visible targets and describe the authorized goal.',model_config=None,max_actions=16,mode='layered_async',heartbeat_seconds=20):
        require(app in ('drawio','jspaint'),'Choose a supported isolated native app')
        self.out=Path(out);self.out.mkdir(parents=True,exist_ok=False);(self.out/'edits').mkdir();self.app_name=app;self.starter=Path(starter);self.config=model_config;self.mode=mode
        self.ledger=TicketLedger(goal,lease_seconds=240,max_actions=max_actions,max_tickets=96,validator=validate_operations);self.anchors=Anchors()
        self.lock=threading.RLock();self.wake=threading.Event();self.control=queue.Queue(maxsize=8);self.status='starting';self.error=None;self.closed=False;self.closing=False
        self.frame_id=0;self.frame_receipt=0;self.frame=None;self.frame_arrays={};self.frame_meta={};self.created=now();self.worker=None;self.capabilities=list(App.draw_caps if app=='drawio' else App.paint_caps)
        self.edits=[];self.model_calls=[];self.model_events=[];self.model_pending=None;self.model_desired=None;self.model_state='offline_manual' if not model_config else 'ready';self.actual_model_calls=0;self.model_failed=False
        self.export_pending=False;self.latest_export=None;self.export_view_notice=None;self.frame_freshness='current';self.external_blocked=0;self.heartbeat_ns=int(heartbeat_seconds*1e9);self.last_heartbeat=now();self.disconnected=False;self.starter_sha=None
    def start(self):
        require(self.worker is None,'Already started');self.worker=threading.Thread(target=self._loop,daemon=False,name='visual-native-owned');self.worker.start();return self
    def heartbeat(self):
        with self.lock:self.last_heartbeat=now()
    def wait_ready(self,timeout=25):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            if self.status=='ready':return
            if self.status in ('error','closed'):raise ContractError(self.error or 'Native app unavailable')
            time.sleep(.05)
        raise TimeoutError('Owned native app not ready')
    def _ready(self):
        require(self.status=='ready' and not self.closing and not self.disconnected,'Owned visual session not ready; reconnect/new session required')
        require(self.frame_freshness=='current','Current native view unavailable after verified Save; open a new session for new input')
    def snapshot(self):
        s=self.ledger.snapshot()
        with self.lock:
            return s|{'status':self.status,'error':self.error,'app':self.app_name,'mode':self.mode,'frameId':self.frame_id,'frameWidth':self.frame_meta.get('width',0),'frameHeight':self.frame_meta.get('height',0),'frameReceiptNs':self.frame_receipt,'frameFreshness':self.frame_freshness,'exportViewNotice':self.export_view_notice,'anchors':self.anchors.snapshot(),'capabilities':self.capabilities,'modelMode':'configured_text_max' if self.config else 'offline_manual','modelState':self.model_state,'modelPending':copy.deepcopy(self.model_pending),'actualModelCalls':self.actual_model_calls,'modelCallCap':self.config.max_calls if self.config else 0,'actualModelHistory':copy.deepcopy(self.model_calls[-12:]),'recentEdits':copy.deepcopy(self.edits[-24:]),'latestExport':copy.deepcopy(self.latest_export),'exportPending':self.export_pending,'closed':self.closed,'actualSharedDesktopInput':0,'externalBrowserRequestsBlocked':self.external_blocked,'wallMs':ms(now()-self.created)}
    def screenshot(self):
        with self.lock:return self.frame
    def latest_export_file(self):
        with self.lock:
            if not self.latest_export:return None
            p=self.out/self.latest_export['file']
            return p if p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==self.latest_export['sha256'] else None
    def _publish(self,rgb):
        t=now();dig=digest(rgb)
        with self.lock:
            self.frame_freshness='current'
            if self.frame_meta.get('sha')==dig:
                self.frame_receipt=t;return
            b=io.BytesIO();Image.fromarray(rgb).save(b,format='PNG');self.frame=b.getvalue();self.frame_id+=1;self.frame_receipt=t
            self.frame_arrays[self.frame_id]=rgb.copy();self.frame_meta={'width':rgb.shape[1],'height':rgb.shape[0],'sha':dig}
            while len(self.frame_arrays)>8:self.frame_arrays.pop(next(iter(self.frame_arrays)))
    def confirm_target(self,data):
        self._ready();require(type(data['frameId'])==int and type(data['version'])==int,'Integer displayed frame and current version required')
        s=self.ledger.snapshot();require(data['version']==s['version'],'Version changed: select current frame')
        require(not s['running'] and not s['inflight'] and not s['checking'] and not s['pending'] and not s['proposal'],'Pause/revoke active work before new target confirmation')
        f=Future()
        try:self.control.put_nowait((copy.deepcopy(data),f));self.wake.set()
        except queue.Full:raise ContractError('Confirmation queue busy; no target granted')
        try:return f.result(timeout=10)
        except TimeoutError:f.cancel();raise ContractError('Native target confirmation timed out; no new input')
    def _confirm_worker(self,app,data):
        with self.lock:
            old=self.frame_arrays.get(data['frameId'])
            require(old is not None,'Displayed screenshot too old; refresh and select again')
        fresh=app.frame()
        with self.ledger.lock,self.lock:
            s=self.ledger.snapshot();require(data['version']==s['version'] and not s['running'] and not s['checking'] and not s['inflight'] and not s['pending'] and not s['proposal'],'Scope changed during selection; re-confirm current version')
            q=self.anchors.confirm(old,fresh,data['frameId'],s['version'],data['id'],data['label'],data['box'],data['allowed'],self.capabilities,data['replace'],data['selectionMs'])
            if data['replace']:
                ev=self.ledger.revise(self.ledger.goal,[],False)
                self.anchors.rows[q['id']]['version']=ev['version']
                self.model_events.append({'kind':'explicit_reconfirmation_invalidated_old_scope','actualNs':now(),'version':ev['version']})
            self._publish(fresh);return self.anchors.public(self.anchors.rows[q['id']])
    def prepare(self,ops,version,origin):
        self._ready();require(origin in ('manual_supplied','shared_actual_initial_compile'),'Use explicit manual proposal or separately labeled shared actual compile')
        ops=validate_operations(ops)
        with self.lock:
            for q in ops:scope_check(q,self.anchors.rows,self.capabilities)
        return self.ledger.propose(ops,version,origin)
    def authorize(self,id,version):
        self._ready()
        with self.ledger.lock,self.lock:
            p=self.ledger.proposal;require(p and p['id']==id and p['version']==version,'Review exact current visible proposal')
            for q in p['operations']:scope_check(q,self.anchors.rows,self.capabilities)
            ids=self.ledger.authorize(id,version);self.wake.set();return ids
    def run(self,step=False):self._ready();self.ledger.start(step);self.wake.set()
    def pause(self):self.wake.set();return self.ledger.pause()
    def cancel(self):
        with self.lock:self.model_desired=None
        self.wake.set();return self.ledger.cancel()
    def revise(self,goal,retain,version,run_retained,ask_model):
        self._ready();require(type(run_retained)==bool and type(ask_model)==bool,'Explicit retention/run/model choices required')
        if ask_model:self._can_request()
        with self.ledger.lock:
            require(version==self.ledger.version,'Stale revision');ev=self.ledger.revise(goal,retain,run_retained)
        with self.lock:
            self.model_desired=None
            if ask_model:self.model_desired={'version':ev['version'],'goal':safe_goal(goal),'requestedNs':now()}
        self.wake.set();return ev
    def _can_request(self):
        require(self.config is not None and not self.model_failed and self.actual_model_calls<self.config.max_calls,'No available explicitly configured text request / cap or earlier failure')
        require(self.model_pending is None and self.model_desired is None,'A real text request is already pending')
    def request_model(self,version):
        self._ready();self._can_request();s=self.ledger.snapshot();require(version==s['version'] and not s['cancelled'] and not s['halted'],'Stale/cancelled scope')
        require(not s['checking'] and not s['inflight'] and all(x['origin']=='explicit_user_retention' for x in s['pending']),'Revise old work before new advisory plan')
        with self.lock:self.model_desired={'version':version,'goal':s['goal'],'requestedNs':now()};self.wake.set()
    def export(self):
        self._ready();self.ledger.pause()
        with self.lock:require(not self.export_pending and self.latest_export is None,'Ordinary native export already requested/completed');self.export_pending=True
        self.wake.set()
    def close(self,wait=True):
        with self.lock:self.closing=True;self.model_desired=None
        self.ledger.cancel();self.wake.set()
        if wait and self.worker and self.worker is not threading.current_thread():self.worker.join((self.config.timeout_seconds if self.config else 0)+30)
        return self.closed
    def _persist(self):
        with self.ledger.lock,self.lock:
            data={'schema':'foveafinch-visual-session-v1','app':self.app_name,'mode':self.mode,'starterSha256':self.starter_sha,'modelMode':'configured_text_max' if self.config else 'offline_manual','actualModelCalls':self.actual_model_calls,'actualModelCostKnown':False,'actualSharedDesktopInput':0,'actualCloseCompleted':self.closed,'status':self.status,'error':self.error,'targetEvents':copy.deepcopy(self.anchors.events),'events':copy.deepcopy(self.ledger.events),'tickets':copy.deepcopy(list(self.ledger.tickets.values())),'edits':copy.deepcopy(self.edits),'modelCalls':copy.deepcopy(self.model_calls),'modelEvents':copy.deepcopy(self.model_events),'latestNativeExport':copy.deepcopy(self.latest_export),'frameFreshness':self.frame_freshness,'exportViewNotice':self.export_view_notice,'outsideBrowserRequestsBlocked':self.external_blocked}
            tmp=self.out/'session-log.tmp';tmp.write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8');tmp.replace(self.out/'session-log.json')
    def _plan(self,rt,task,payload,start):
        if not getattr(rt,'_identified',False):
            ident=rt.identify()
            if ident.get('listedExactRequestedModel') is not True:return {'version':task['version'],'finish':'exact_model_unavailable','actualRequestMade':False,'identification':ident,'actualCompletedNs':now()}
            rt._identified=True
        st=now();start.set();ans=rt.infer(PROMPT,json.dumps(payload,ensure_ascii=False),timeout=self.config.timeout_seconds,max_tokens=16384)
        done=now();r={'version':task['version'],'actualRequestMade':True,'actualStartedNs':st,'actualCompletedNs':done,'publicModel':ans['publicModel'],'finish':ans['finish'],'elapsedMs':ans['elapsedMs'],'usage':ans['usage'],'reasoningReturned':ans.get('reasoningReturned',False),'requestedEffort':ans['requestedEffort'],'requestedMaxCompletion':ans['requestedMaxCompletion'],'actualResponseContentSha256':hashlib.sha256(ans.get('raw','').encode()).hexdigest(),'visibleInput':payload}
        if ans['finish']=='transport_error':r['errorType']=ans.get('errorType');r['httpStatus']=ans.get('httpStatus')
        if ans['finish']=='stop':
            try:
                s=ans['raw'].strip()
                if s.startswith('```') and s.endswith('```'):s=s.split('\n',1)[1].rsplit('```',1)[0].strip()
                o=json.loads(s);require(type(o)==dict and set(o)=={'operations'} and type(o['operations'])==list,'Invalid model block');r['parsedOperations']=validate_operations(o['operations']) if o['operations'] else []
            except Exception:r['finish']='invalid_typed_response'
        return r
    def _model_result(self,r,rt):
        s=self.ledger.snapshot();current=r['version']==s['version'] and not s['cancelled'] and not s['halted'] and not self.closing
        self.actual_model_calls=rt.calls
        if not current:r['disposition']='stale_response_discarded'
        elif r['finish']=='stop' and 'parsedOperations' in r:
            try:
                ops=r['parsedOperations'];seen={canonical(q['operation']) for q in s['pending']}
                require(not any(canonical(q) in seen for q in ops),'Model duplicated retained current operation')
                for q in ops:scope_check(q,self.anchors.rows,self.capabilities)
                if ops:self.ledger.propose(ops,r['version'],'actual_text_max_proposal');r['disposition']='awaiting_explicit_user_approval'
                else:r['disposition']='empty_no_action'
            except Exception:r['disposition']='invalid_or_superseded_proposal'
        else:r['disposition']='failed_no_retry';self.model_failed=True
        if r.get('actualRequestMade'):
            m0=r['actualStartedNs'];m1=r['actualCompletedNs']
            r['verifiedActionRequestOverlap']=[{'ticketId':q['ticketId'],'actualOverlapMs':ms(max(0,min(q['actualCompletedNs'],m1)-max(q['actualFirstInputNs'],m0))),'startedWhilePending':m0<=q['actualFirstInputNs']<m1} for q in self.edits if q.get('ok') and q.get('actualFirstInputNs') is not None and max(q['actualFirstInputNs'],m0)<min(q['actualCompletedNs'],m1)]
        self.model_calls.append(r);self.model_pending=None;self.model_state=r['disposition']
    def _export_worker(self,app):
        """Native Save, downloadable bytes, and post-save current view are
        distinct. A failed screenshot after successful native Save cannot
        invalidate the verified downloadable artifact or silently rearm work.
        No second Save; only bounded read-only screenshot checks."""
        self.ledger.pause()
        try:
            try:
                f=app.save()
                content=f.read_bytes()
                require(bool(content),'Empty actual native Save')
                record={'file':f.name,'sha256':hashlib.sha256(content).hexdigest(),'bytes':len(content),'actualNativeUiSave':True,'actualNs':now()}
            except Exception as ex:
                self.error='Native Save not verified: '+type(ex).__name__
                return
            self.latest_export=record;self.error=None
            attempts=[]
            for i in range(3):
                try:
                    rgb=app.frame();self._publish(rgb)
                    record['postSaveView']={'state':'current_frame_reobserved','attempts':attempts+[{'actualFrameObserved':True}],'frameId':self.frame_id,'actualReceiptNs':self.frame_receipt}
                    self.export_view_notice=None
                    break
                except Exception as ex:
                    attempts.append({'actualFrameObserved':False,'errorType':type(ex).__name__})
                    if i<2:time.sleep(.15)
            else:
                # Exact bytes of the last successfully verified native frame
                # remain available as explicitly historical evidence only.
                # No unsafe recapture, extra Save, or admission on lost context.
                self.frame_freshness='last_verified'
                record['postSaveView']={'state':'last_verified_frame_only','attempts':attempts,'frameId':self.frame_id,'actualReceiptNs':self.frame_receipt}
                self.export_view_notice='Native Save verified and downloadable. Current view could not be re-observed after Save; only the last verified frame is available. Open a new session for new input.'
                self.ledger.cancel()
        finally:
            self.export_pending=False
    def _loop(self):
        app=None;pool=None;future=None;rt=None
        try:
            app=App(self.app_name,self.starter,self.out);self.starter_sha=app.sha
            exec=Executor(app,self.anchors,self.ledger,self.out,self._publish);self._publish(app.frame());self.status='ready'
            if self.config:
                rt=ApiRuntime(self.config.base,self.config.model,self.config.key,self.config.public_name,effort='max');pool=ThreadPoolExecutor(max_workers=1)
            self._persist()
            while not self.closing:
                if now()-self.last_heartbeat>self.heartbeat_ns and not self.disconnected:
                    self.disconnected=True;self.ledger.cancel();self.model_desired=None;self.error='Panel disconnected. All unadmitted tickets revoked; close and reopen.'
                # Explicit target selection; worker captures fresh actual RGB.
                try:
                    data,f=self.control.get_nowait()
                    if not f.done():
                        try:f.set_result(self._confirm_worker(app,data))
                        except Exception as ex:f.set_exception(ex)
                    self.control.task_done();self._persist()
                except queue.Empty:pass
                if future is not None and future.done():
                    try:r=future.result()
                    except Exception:r={'version':self.ledger.version,'finish':'runtime_error','actualRequestMade':False,'actualCompletedNs':now()}
                    with self.ledger.lock,self.lock:self._model_result(r,rt)
                    future=None;self._persist()
                if self.model_desired and future is None and not self.disconnected:
                    with self.ledger.lock,self.lock:
                        task=self.model_desired;self.model_desired=None;s=self.ledger.snapshot()
                        if task['version']==s['version'] and not s['cancelled'] and not s['halted'] and rt.calls<self.config.max_calls:
                            rgb=app.frame();self._publish(rgb);visible=self.anchors.snapshot()
                            # Current exact patch proof, no planner image bytes.
                            for q in visible:
                                try:self.anchors.prove(q['id'],rgb);q['proofState']='current_exact_pixels'
                                except ContractError:q['proofState']='HOLD_reconfirm'
                            payload={'currentUserRequest':task['goal'],'currentGoalVersion':task['version'],'actualUserConfirmedVisibleAnchors':visible,'alreadyVerifiedOperations':[q['operation'] for q in self.edits if q.get('ok')],'pendingStableOperations':[q['operation'] for q in s['pending'] if q['origin']=='explicit_user_retention'],'actualRgbSha256':digest(rgb),'capabilities':self.capabilities}
                            begin=threading.Event();future=pool.submit(self._plan,rt,task,payload,begin);self.model_pending={'version':task['version'],'actualQueuedNs':now(),'publicModel':self.config.public_name};self.model_state='actual_request_pending'
                    # A real request may be initiated on the worker; don't
                    # pretend a queued future equals an in-flight model call.
                    if future is not None:begin.wait(1.0)
                if self.export_pending and not self.disconnected:
                    self._export_worker(app);self._persist()
                q=None if self.disconnected else self.ledger.dispatch()
                if q:
                    r=exec.execute(q);self.ledger.finish(q['id'],r)
                    with self.lock:self.edits.append(r);self.external_blocked=app.blocked()
                    self._persist();continue
                self.wake.wait(.08);self.wake.clear()
        except Exception as ex:self.status='error';self.error='Owned visual session failed: '+type(ex).__name__
        finally:
            self.ledger.cancel()
            if pool:
                pool.shutdown(wait=True)
                if future is not None:
                    try:
                        with self.ledger.lock,self.lock:self._model_result(future.result(),rt)
                    except Exception:pass
            if app:
                try:self.external_blocked=app.blocked();app.close()
                except Exception:pass
            self.closed=True
            if self.status!='error':self.status='closed'
            self._persist()
