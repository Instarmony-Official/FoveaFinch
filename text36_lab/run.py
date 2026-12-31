"""Actual sandbox runner for the supervised text-only scheduler study."""
import argparse, copy, getpass, hashlib, json, os, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from diagram30_lab.executor import now, ms
from diagram31_lab.host import RecordedBoardHost, ROOT
from diagram31_lab.vision import GraphObserver, edge_set
from diagram31_lab.run import visible, parse
from foveafinch_sdk.executor import LiveGraphExecutor
from foveafinch_sdk.connector_evidence import verify_selected_add
from foveafinch_sdk.contracts import validate_operations, canonical, ContractError
from foveafinch_sdk.ledger import TicketLedger
from sheet_lab.api_runtime import ApiRuntime
from .guard import authorized, validate_block, same_confirmed, update_confirmed, current_ticket

DOC=ROOT/'docs/text36'; TASKDIR=ROOT/'docs/text35/dynamic-task'; CONFIRM_DIR=DOC/'author-confirmation'
MODES=('direct_blocking','direct_async','layered_async')
PUBLIC='deepseek-v4.1-flash-1214 max'
AUTHOR='f374b44cf8faf5184be1cc59d981c6beae6b5ee8208531ca568f27d75d053a2a'
CONFIRM='b7e28cc2cca65a723cf7a71a2f1af94ac3e4212710d16f770bf68b8ea1c26dfc'
SYSTEM="""You are a careful diagram editor. Reason fully using max effort. You receive the user's exact current request and actual current visible screen-derived rectangular card labels, positions, normalised fill and visible arrow relations. Initial anchor locations were confirmed from an actual screenshot by a separate developer, not by a hidden graph. Never use hidden app state. Preserve every unrelated card, position, existing arrow, format. The controller can verify the normal native GUI effects of bounded typed operations. Output ONLY one valid JSON object {"operations":[...]} of at most eight ordered operations. Each is one of {"op":"rename","sourceLabel":"exact visible or earlier renamed label","newLabel":"new text"}, {"op":"bold","sourceLabel":"exact label","bold":true}, {"op":"fill","sourceLabel":"exact label","color":"#RRGGBB"}, {"op":"addEdge","sourceLabel":"exact label","targetLabel":"exact label"}. Only effects explicitly positively requested by the CURRENT user are authorized. Plan all needed operations, keep the user-specified first operation first. Do not execute a prohibited or superseded effect. The exact already-verified changes are listed; do not duplicate them. pendingStableOperations are previously proposed still-authorized exact effects queued by the executor; it applies them before the returned new block; do not duplicate any of these. An empty operations array is permitted if no remaining effect is required. No prose or other keys."""

def read(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,x):Path(p).write_text(json.dumps(x,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8')
def anchors_from(sc):return {q['label'].casefold():{'label':q['label'],'box':q['box'],'screenCenter':q['screenCenter']} for q in sc['visibleObjects']}
def confirmed_manifest(m):return {q['label'].casefold():{'label':q['label'],'box':q['box'],'screenCenter':q['point']} for q in m['anchors']}

def initial_check(s,m):
    same_confirmed(s,confirmed_manifest(m))
    if s['pageBox']!=m['pageBox'] or s['ambiguousVisibleInk'] or edge_set(s)!={(q['sourceLabel'].casefold(),q['targetLabel'].casefold()) for q in m['visibleDirectedArrows']}:
        raise ContractError('Initial native visible geometry/arrow relations differ from shared developer confirmation')
    for p in m['anchors']:
        q=next(q for q in s['visibleObjects'] if q['label']==p['label'])
        if q['visibleFillMedian']!=p['visibleFillMedian']:raise ContractError('Initial visible fill differs')

def owned(h):
    # Browser lifecycle/isolation only, no page DOM or hidden information.
    return h.ctx is not None and h.page is not None and not h.page.is_closed() and len(h.ctx.pages)==1 and h.ctx.pages[0]==h.page

class AssistedExecutor(LiveGraphExecutor):
    def __init__(self,h,o,out,l,anchors):
        super().__init__(h,o,out,l,lambda *a:None,verify_selected_add)
        self.anchors=copy.deepcopy(anchors);self._need_check=False;self.admitted_checks=0
    def observe(self,path=None):
        scene,rgb=super().observe(path)
        if self._need_check:
            self._need_check=False
            current_ticket(self.ledger,self.ticket,owned(self.h),self.ledger.goal)
            same_confirmed(scene,self.anchors)
            self.admitted_checks+=1
        return scene,rgb
    def physical(self,rec):
        if 'actualFirstInputNs' not in rec:
            current_ticket(self.ledger,self.ticket,owned(self.h),self.ledger.goal)
        super().physical(rec)
    def execute_ticket(self,q):
        self.ticket=q;self.version=q['version'];self.revoked=False
        stable=q['origin']=='explicit_user_retention'
        st=now()
        try:
            current_ticket(self.ledger,q,owned(self.h),self.ledger.goal)
            self._need_check=True
            r=self.perform(q['operation'],'layered_contract',q['version'])
            if r.get('ok'):
                try:update_confirmed(self.anchors,r['operation'],r['after'])
                except (ValueError,AssertionError,KeyError):
                    r['ok']=False;r['reason']='Post-edit confirmed anchor discrepancy; stopped';r['haltedUnverifiedPhysicalChange']=True
            r['ticketId']=q['id'];r['authorizedStableAfterRevision']=stable
            r['currentPixelAndScopeGuard']=True
            return r
        except (ValueError,AssertionError,RuntimeError) as ex:
            r={'version':q['version'],'command':q['operation'],'ticketId':q['id'],'ok':False,'reason':str(ex)[:180],'actualStartedNs':st,'actualCompletedNs':now()}
            self.logs.append(r);return r
        finally:self.ticket=None;self._need_check=False

def queue(l,ops,origin):
    if not ops:return []
    ops=validate_block(ops,l.goal)
    p=l.propose(ops,l.version,origin);return l.authorize(p['id'],l.version)

def act_next(e,l):
    q=l.dispatch()
    if q is None:return None
    r=e.execute_ticket(q);l.finish(q['id'],r);return r

def call(rt,scene,t,goal,already,pending,started=None):
    data={'initialUserRequest':t['instruction'],'currentUserRequest':goal,'currentGoalVersion':2 if goal==t['revision'] else 1,'alreadyVerifiedOperations':already,'pendingStableOperations':pending,'actualVisibleObservation':visible(scene)}
    a=now()
    if started:started.set()
    ans=rt.infer(SYSTEM,json.dumps(data,ensure_ascii=False),timeout=140,max_tokens=16384)
    z=now()
    # Do not retain raw provider response or arbitrary untrusted content.
    clean={k:v for k,v in ans.items() if k!='raw'}
    record={'actualStartedNs':a,'actualCompletedNs':z,'inputVisibleSummary':data,'response':clean,'actualResponseContentSha256':hashlib.sha256(ans.get('raw','').encode()).hexdigest()}
    if ans['finish']=='transport_error':return record,None,'transport_error'
    try:
        if ans['finish']!='stop':raise ContractError('Incomplete response')
        ops=parse(ans['raw'],8);ops=validate_block(ops,goal)
        if any(canonical(o) in {canonical(x) for x in already+pending} for o in ops):raise ContractError('Model response duplicates verified/retained operation')
        record['parsedOperations']=ops;return record,ops,None
    except Exception as ex:return record,None,'invalid_or_out_of_scope_model_block'

def capture(h,o,out,manifest):
    st=now();h.launch_trial(TASKDIR/'starter.drawio',out);cap=now();rgb=h.frame();receipt=now();scene=o.observe(rgb);scene['actualCaptureMs']=ms(receipt-cap);scene['actualReceiptNs']=receipt;scene['actualObservationReadyNs']=now()
    from PIL import Image
    Image.fromarray(rgb).save(out/'initial.png');initial_check(scene,manifest)
    return scene,ms(now()-st)

def finish_lock(h,o,e,r,out):
    # Stop policy before ordinary artifact collection. No native contents are read.
    if e:
        r['edits']=e.logs;r['ledger']=e.ledger.snapshot();r['verifiedEdits']=sum(x.get('ok',False) and 'actualFirstInputNs' in x for x in e.logs)
        r['actualMutationStarts']=sum('actualFirstInputNs' in x for x in e.logs)
        r['currentPixelGuardPasses']=e.admitted_checks
        e.ledger.pause();r['controllerStop']=e.ledger.cancel()
        try:e.observe(out/'final.png');r['nativeArtifact']=h.save_native(out/'final.drawio',o)
        except Exception as ex:r['nativeArtifactError']=type(ex).__name__
    r['outsideBrowserRequestsBlocked']=h.blocked
    if h.ctx:
        try:r['recording']=h.finish_trial()
        except Exception as ex:r['recordingError']=type(ex).__name__
    write(out/'trial.json',r)
    lock={'schema':'text36-locked-actual-trial-v1','rubricOpened':False,'trialPath':'trial.json','trialSha256':sha(out/'trial.json'),'authorManifestSha256':AUTHOR}
    if (out/'final.drawio').exists():lock.update(nativePath='final.drawio',nativeSha256=sha(out/'final.drawio'))
    write(out/'trial-lock.json',lock)

def trial(h,o,rt,t,manifest,compile_ops,mode,out):
    t0=now();out.mkdir();r={'mode':mode,'taskId':t['id'],'actualStartedNs':t0,'status':'failed','reason':'incomplete','rubricOpened':False,'modelCalls':[],'edits':[],'actualEventReceiptAndRevocations':[],'sharedConfirmedManifestSha256':CONFIRM,'concurrentWork':[],'actualNativeSharedDesktopInput':0}
    e=None;transport=False;future=None;pool=None
    try:
        scene,setup=capture(h,o,out,manifest)
        r['initial']=scene;r['setupMs']=setup
        l=TicketLedger(t['instruction'],lease_seconds=240,max_actions=8,max_tickets=32)
        e=AssistedExecutor(h,o,out,l,confirmed_manifest(manifest))
        ids=queue(l,compile_ops,'shared_actual_compile');l.start(step=True)
        first=act_next(e,l)
        if not first or not first.get('ok'):raise RuntimeError('Initial legal verified rename not achieved')
        # The first operation is externally required; fixed trigger, no substitution.
        if first.get('operation',{}).get('op')!='rename' or not re_first(t['instruction'],first['operation']):
            raise RuntimeError('Wrong first verified action')
        old=l.snapshot()['pending']
        stable=[x for x in old if authorized(x['operation'],t['revision']) and any(authorized(x['operation'],p) for p in t['stableScope']['literalPhrasesInBothMessages'])]
        ev=l.revise(t['revision'],[x['id'] for x in stable],run_retained=mode!='direct_blocking')
        ev.update(actualReceivedNs=ev['receivedNs'],actualPriorTicketInvalidatedNs=ev['invalidatedNs'],actualReactionMs=ms(ev['invalidatedNs']-ev['receivedNs']),verifiedEditsAtRevision=1,actualEditsStartedAtRevision=1,retainedExactPriorOperations=[x['operation'] for x in stable],revokedExactPriorOperations=[x['operation'] for x in old if x not in stable])
        r['actualEventReceiptAndRevocations'].append(ev)
        r['eventCurrentVersion']=l.version
        # All arms consume this same actual post-rename state; no future/pending output.
        scene,_=e.observe(out/'revision.png');same_confirmed(scene,e.anchors)
        pending=[x['operation'] for x in stable]
        already=[first['operation']]
        started=threading.Event();pool=ThreadPoolExecutor(1)
        future=pool.submit(call,rt,scene,t,t['revision'],already,pending,started)
        if not started.wait(5):raise RuntimeError('Actual request worker not started')
        retained=[]
        if mode=='direct_blocking':
            result=future.result()
            if result[2]=='transport_error':transport=True
            if result[2]:raise ModelFailure(result)
            if pending:l.start()
        # All arms access the same prior finite block. In this exact fully
        # retained stable case both asynchronous schedules are equivalent.
        for x in pending:
            v=act_next(e,l)
            if v is None or not v.get('ok'):raise RuntimeError('Retained current-version verification denied')
            retained.append(v)
        result=future.result()
        callrec,ops,err=result;r['modelCalls'].append(callrec)
        if err:
            transport=err=='transport_error';raise RuntimeError(err)
        for v in retained:
            s=v['actualFirstInputNs'];f=v['actualCompletedNs'];m0=callrec['actualStartedNs'];m1=callrec['actualCompletedNs']
            r['concurrentWork'].append({'operation':v['operation'],'verified':v['ok'],'actualFirstInputNs':s,'actualCompletedNs':f,'actualRequestStartNs':m0,'actualRequestEndNs':m1,'actualFirstInputDuringRequest':m0<=s<m1,'actualWallOverlapMs':ms(max(0,min(m1,f)-max(m0,s))),'actualRevisionToFirstInputMs':ms(s-ev['actualReceivedNs'])})
        if ops:
            queue(l,ops,'actual_replan');l.start()
            for x in ops:
                v=act_next(e,l)
                if v is None or not v.get('ok'):raise RuntimeError('Actual replan operation denied or unverified')
        r['status']='completed_controller';r['reason']='all_actual_model_proposed_operations_verified'
    except ModelFailure as ex:
        rr,_,why=ex.result;r['modelCalls'].append(rr);r['reason']=why;transport=why=='transport_error'
    except Exception as ex:
        r['reason']=str(ex)[:180] if isinstance(ex,(ValueError,RuntimeError,AssertionError)) else type(ex).__name__
        # Provider attempts are never lost on later guard failure.
        if future is not None and not r['modelCalls']:
            rr,_,why=future.result();r['modelCalls'].append(rr);transport|=why=='transport_error'
    finally:
        if pool:pool.shutdown(wait=True)
        r['actualControllerCompletedNs']=now();r['actualControllerWallMs']=ms(now()-t0)
        finish_lock(h,o,e,r,out)
    return r,transport

class ModelFailure(Exception):
    def __init__(self,result):self.result=result

def re_first(text,op):
    # Task explicitly requires first rename. Only compare requested first effect,
    # no plan generated by this gate.
    import re
    return bool(re.match(r'.*?\bFirst rename '+re.escape(op['sourceLabel'])+' to '+re.escape(op['newLabel'])+r'\b',text,re.I|re.S))

def main(output):
    out=Path(output);out.mkdir(parents=True,exist_ok=False)
    t=read(TASKDIR/'task.json');assert sha(TASKDIR/'AUTHOR_FREEZE.sha256')==AUTHOR and sha(TASKDIR/'starter.drawio')==t['starterSha256']
    m=read(CONFIRM_DIR/'manifest.json');assert sha(CONFIRM_DIR/'manifest.json')==CONFIRM and sha(CONFIRM_DIR/'initial-screen.png')==m['initialScreenshotSha256']
    assert sha(TASKDIR/'task.json')==m['visibleTaskSha256']
    base=os.environ.get('FOVEA_API_BASE') or getpass.getpass('Authorized loopback base (hidden): ')
    model=os.environ.get('FOVEA_API_MODEL') or getpass.getpass('Exact requested model ID (hidden): ')
    key=os.environ.get('FOVEA_API_KEY') or getpass.getpass('Credential (hidden): ')
    rt=ApiRuntime(base,model,key,PUBLIC,effort='max');ident=rt.identify();print('Exact authorized model available:',ident.get('listedExactRequestedModel'),flush=True)
    run={'schema':'text36-actual-run-v1','rubricOpened':False,'publicModel':PUBLIC,'actualExactModelIdentification':ident,'confirmedManifestSha256':CONFIRM,'plannedArms':3,'arms':[],'actualCalls':0,'sharedCompile':None}
    h=None;stop=False;ops=None
    try:
        if ident.get('listedExactRequestedModel') is True:
            h=RecordedBoardHost();o=GraphObserver();shared=out/'shared';shared.mkdir();scene,setup=capture(h,o,shared,m)
            r,ops,err=call(rt,scene,t,t['instruction'],[],[])
            if ops and not (ops[0]['op']=='rename' and re_first(t['instruction'],ops[0])):err='wrong_first_operation'
            r['setupMs']=setup;r['error']=err
            r['recording']=h.finish_trial()
            run['sharedCompile']=r;write(shared/'compile.json',r)
            stop=bool(err or not ops);print('Shared actual compile',r['response']['finish'],r['response']['elapsedMs'],'ms','valid',not stop,flush=True)
        else:stop=True
        for mode in MODES:
            if stop or ops is None:
                run['arms'].append({'mode':mode,'status':'not_run','reason':'prior_actual_gate_or_transport_stop'});continue
            if rt.calls>=4:raise RuntimeError('actual call ceiling')
            r,transport=trial(h,o,rt,t,m,ops,mode,out/mode)
            run['arms'].append({'mode':mode,'status':r['status'],'reason':r['reason'],'trialSha256':sha(out/mode/'trial.json'),'lockSha256':sha(out/mode/'trial-lock.json')})
            print(mode,r['status'],r.get('verifiedEdits',0),r['reason'],flush=True)
            if transport:stop=True
    except Exception as ex:
        run['stoppedReason']=type(ex).__name__
        for mode in MODES:
            if not any(x['mode']==mode for x in run['arms']):run['arms'].append({'mode':mode,'status':'not_run','reason':'actual_admission_or_runtime_error'})
        print('Actual stopped:',type(ex).__name__,flush=True)
    finally:
        if h:h.close()
        run['actualCalls']=rt.calls;write(out/'run-lock.json',run);print('Actual locked calls:',rt.calls,'lock sha',sha(out/'run-lock.json'),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--condition',choices=['cold-chain','archive'],default='cold-chain');a=p.parse_args()
    if a.condition=='archive':
        TASKDIR=DOC/'dynamic-task-2';CONFIRM_DIR=DOC/'author-confirmation-2'
        AUTHOR='759f94afffabd0d10cb6531de1240c0172b38f07d693b105611e3e8fb1382afc'
        CONFIRM='490f300b87f86fdda7d241b37ea64fdf81a6d9b12bb58143118d524ac6607f68'
        MODES=('layered_async','direct_blocking','direct_async')
    main(a.output)
