"""Actual matched Max requests, full blocks, safe versioned concurrent stable work.
The controller never imports the native scorer or author fixture/rubric.
"""
import argparse,getpass,hashlib,json,os,threading,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from diagram30_lab.executor import now,ms
from diagram30_lab.run import PUBLIC
from sheet_lab.api_runtime import ApiRuntime
from .host import RecordedBoardHost,ROOT
from .vision import GraphObserver
from .executor import GraphExecutor,stable_key,semantic
D=ROOT/'docs/diagram31';REG=D/'registration.json'
def read(p):return json.loads(Path(p).read_bytes())
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,o):Path(p).write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
BASE='''You are a careful expert graph and diagram editor. The user describes how the real native editable diagram should be changed. Use ONLY the current genuine screenshot-derived visual labels, page geometry and visible directed ink relations below. No hidden graph, DOM or file access. Shapes are existing rectangles. Preserve every unrelated card and valid arrow; never create/delete cards. All directed arrows must be genuinely attached to source and target. An arrow relation is a pair of exact visible source/target labels. Distinguish observed edges from ambiguous ink; do not guess a deletion where the path is not visibly resolved. You can reason globally and output all required operations in one block (maximum 8 operations) including future labels created by earlier renames. Coordinate values in document units reflect actual observed pixels, not a hidden graph. For any exact center placement use the user's required midpoint or alignment, not a loose region. Prioritize the explicitly requested first operation. Do not preemptively act on an unknown revision. Respect the CURRENT request, verified edits and hard cancellation. When pendingStableOperations is nonempty, those particular exact operations are already in the independent executor's authorized queue: plan the remaining revised actions only; do not duplicate those operations. If no change is needed, return an empty array. Reason fully using max effort. Return ONLY valid JSON object {"operations":[...]} without code or prose. No arbitrary keys or instructions to the executor.'''
def prompt(mode):
    if mode=='direct_coordinates':
        schema='''Each operation is a typed object. rename: {"op":"rename","sourceLabel":"exact current or expected visible label","sourcePoint":[screenX,screenY],"newLabel":"new label"}; addEdge: {"op":"addEdge","sourceLabel":"visible A","sourcePoint":[screenX,screenY],"targetLabel":"visible B","targetPoint":[screenX,screenY]}; removeEdge: {"op":"removeEdge","sourceLabel":"visible A","targetLabel":"visible B","hitPoint":[screenX,screenY]} use current visible edge's safeScreenHit; fill: {"op":"fill","sourceLabel":"exact label","sourcePoint":[screenX,screenY],"color":"#F8CECC"} use requested light hex fill; bold: {"op":"bold","sourceLabel":"exact label","sourcePoint":[screenX,screenY],"bold":true}; move: {"op":"move","sourceLabel":"exact label","sourcePoint":[screenX,screenY],"targetPoint":[desired screen center x,y]}. Calculate exact screen source/target centers from current visible coordinates and predict changes caused by earlier actions.'''
    else:
        schema='''Each operation is a typed object. rename: {"op":"rename","sourceLabel":"exact current or expected visible label","newLabel":"new label"}; addEdge: {"op":"addEdge","sourceLabel":"visible A","targetLabel":"visible B"}; removeEdge: {"op":"removeEdge","sourceLabel":"visible A","targetLabel":"visible B"}; fill: {"op":"fill","sourceLabel":"exact label","color":"#F8CECC"} use requested light hex fill; bold: {"op":"bold","sourceLabel":"exact label","bold":true}; move: {"op":"move","sourceLabel":"exact label","targetDocumentCenter":[document X,Y]}. Executor resolves exact CURRENT visible label geometry and source/target point.'''
    return BASE+'\n'+schema

def parse(a,n):
    s=a.strip()
    if s.startswith('```') and s.endswith('```'):s=s.split('\n',1)[1].rsplit('```',1)[0].strip()
    o=json.loads(s);assert isinstance(o,dict) and set(o)=={'operations'} and isinstance(o['operations'],list) and len(o['operations'])<=n and all(isinstance(x,dict) for x in o['operations']),'Invalid bounded typed block'
    return o['operations']

def visible(s):
    return {k:s[k] for k in ('pageBox','pageSizeDocument','visibleObjects','visibleEdges','ambiguousVisibleInk','allVisibleLabelsUniqueReadable','visibleGraphFullyResolved')}

def payload(e,t,current,s,pending=None,failure=None):
    return {'initialUserRequest':t['instruction'],'currentUserRequest':current,'currentGoalVersion':e.version,'alreadyVerifiedOperations':[r['operation'] for r in e.logs if r.get('ok')],'pendingStableOperations':[semantic(x) for x in (pending or [])],'lastGuardFailure':failure,'observation':visible(s)}

def build_call(rt,reg,mode,e,t,current,scene,deadline,pending=None,failure=None,started=None):
    data=payload(e,t,current,scene,pending,failure);st=now()
    if started:started.set()
    ans=rt.infer(prompt(mode),json.dumps(data,ensure_ascii=False),timeout=max(5,min(reg['maxModelSeconds'],(deadline-st)/1e9-2)),max_tokens=reg['completionBudget'])
    return {'requestMode':mode,'goalVersion':data['currentGoalVersion'],'actualStartedNs':st,'actualCompletedNs':now(),'actualObservationSha256':scene['actualRgbSha256'],'actualInputVisibleSummary':data,'response':ans}
def response_ops(call,reg,abort):
    ans=call['response']
    if ans['finish']=='transport_error':
        abort['transportErrors']+=1
        if ans.get('httpStatus') in (401,403,429) or abort['transportErrors']>=2:abort['stop']=True
        call['parseOk']=False
        return None,'real_model_transport_error'
    try:
        ops=parse(ans.get('raw',''),reg['maxOperationsPerBlock']);call['parsedOperations']=ops;call['parseOk']=True;return ops,None
    except (ValueError,AssertionError,IndexError):call['parseOk']=False;return None,'invalid_actual_model_output'

def run_trial(h,obs,rt,reg,t,mode,out,deadline,abort):
    st=now();out.mkdir(exist_ok=False,parents=True);rec={'taskId':t['id'],'mode':mode,'publicModel':PUBLIC,'starterSha256':reg['starterSha256'][t['id']],'modelCalls':[],'actualEventReceiptAndRevocations':[],'concurrentWork':[],'edits':[],'status':'in_progress','actualNativeSharedDesktopInput':0,'rubricOpened':False,'modelInputOnlyCurrentVisiblePixelsSummary':True,'initialApiCount':rt.calls};e=None
    future=None;pool=None
    try:
        starter=D/'starters'/(t['fixtureId']+'.drawio');assert digest(starter)==rec['starterSha256'];h.launch_trial(starter,out);e=GraphExecutor(h,obs,out);scene,_=e.observe(out/'initial.png');rec['initial']=scene;rec['setupWallMs']=ms(now()-st);assert scene['allVisibleLabelsUniqueReadable'],'Initial OCR labels ambiguous'
        latest=t['instruction'];revision=False;failure=None;pending=[];next_call=None
        while not e.revoked and len(rec['modelCalls'])<reg['maxCallsPerTrial'] and e.starts<reg['maxPhysicalOperationsPerTrial'] and not abort['stop']:
            if deadline-now()<8e9 or rt.calls>=reg['maxActualModelCalls']:rec['reason']='global_actual_budget';break
            scene,_=e.observe();assert scene['allVisibleLabelsUniqueReadable'],'Current OCR labels ambiguous'
            if pending:
                # This real request runs on an API-only worker, while the
                # main Playwright thread independently applies existing
                # exact user-authorized current-version stable tickets.
                started=threading.Event();pool=ThreadPoolExecutor(max_workers=1)
                future=pool.submit(build_call,rt,reg,mode,e,t,latest,scene,deadline,list(pending),failure,started)
                assert started.wait(5),'No actual API request worker start'
                stable_logs=[];stable_failure=False;planned=list(pending);pending=[]
                for c in planned:
                    if deadline-now()<1e9 or e.revoked or e.starts>=reg['maxPhysicalOperationsPerTrial']:stable_failure=True;break
                    z=e.perform(c,mode,e.version,stable=True);stable_logs.append(z)
                    if not z['ok']:stable_failure=True;break
                call=future.result();future=None;pool.shutdown();pool=None
                concurrency=[]
                for z in stable_logs:
                    if z.get('actualFirstInputNs') is None:continue
                    s=z['actualFirstInputNs'];f=z['actualCompletedNs'];m0=call['actualStartedNs'];m1=call['actualCompletedNs']
                    overlap_ns=max(0,min(f,m1)-max(s,m0));event=rec['actualEventReceiptAndRevocations'][-1]
                    concurrency.append({'operation':z.get('operation'),'verified':z['ok'],'actualEditStartNs':s,'actualEditEndNs':f,'actualRequestStartNs':m0,'actualRequestEndNs':m1,'actualWallOverlapMs':ms(overlap_ns),'actualFirstInputDuringRequest':m0<=s<m1,'actualRevisionToFirstInputMs':ms(s-event['actualReceivedNs'])})
                rec['concurrentWork']+=concurrency;call['independentStableOperationsExecuted']=len(stable_logs);call['allStableOperationsVerified']=not stable_failure and all(z['ok'] for z in stable_logs) and len(stable_logs)==len(planned)
                rec['modelCalls'].append(call);ops,err=response_ops(call,reg,abort)
                if stable_failure:rec['reason']='stable_scope_guard_or_verification_failure_while_replanning';break
                if err:rec['reason']=err;break
            else:
                call=build_call(rt,reg,mode,e,t,latest,scene,deadline,failure=failure);rec['modelCalls'].append(call);ops,err=response_ops(call,reg,abort)
                if err:
                    rec['reason']=err
                    # Never retry actual failed transport. A malformed completed
                    # response can consume the task's one remaining request.
                    if err=='real_model_transport_error':break
                    failure=err;continue
            if ops is None:break
            if not ops:rec['reason']='actual_model_empty_block';break
            needs_replan=False
            for i,c in enumerate(ops):
                if e.starts>=reg['maxPhysicalOperationsPerTrial'] or deadline-now()<1e9:rec['reason']='physical_action_or_wall_budget';break
                # Only the most recent real plan may act; stale stable tickets are reissued above.
                z=e.perform(c,mode,e.version)
                if not z['ok']:
                    rec['reason']='guard_denied_or_unverified_actual_edit';failure=z.get('reason');needs_replan=not e.revoked;call['discardedAfterFailedGuard']=len(ops)-i-1;break
                if t.get('revision') and not revision and e.verified==t['revision']['afterVerifiedEdits']:
                    revision=True;latest=t['revision']['message'];old=ops[i+1:];ev=e.revise(latest,t['revision']['stableAuthorization'],t['instruction']);rec['actualEventReceiptAndRevocations'].append(ev)
                    allowed=set(e.stable);e.deniedOld={stable_key(x) for x in old if stable_key(x) not in allowed};ev['oldBlockInvalidatedCount']=len(old)
                    # Only already returned real model actions, explicit identical
                    # user authorization in both messages, and exact current-frame
                    # revalidation may survive. No synthesized author answer.
                    pending=[]
                    if mode=='layered_contract' and not e.revoked:
                        seen=set()
                        for x in old:
                            k=stable_key(x)
                            if k in allowed and k not in seen:pending.append(x);seen.add(k)
                    ev['stablePriorActualModelActionsReticketed']=[semantic(x) for x in pending];ev['discardedOldBlockMoves']=len(old)-len(pending);call['discardedByRevision']=len(old)
                    rec['reason']='user_scope_cancel' if e.revoked else 'user_correction_requires_new_plan';needs_replan=not e.revoked;failure=None;break
            else:
                rec['reason']='actual_model_block_completed';break
            if not needs_replan:break
        rec['revokedAtFinish']=e.revoked;rec['actualPhysicalOperationsStarted']=e.starts;rec['actualUndoKeys']=e.undos;rec['verifiedEdits']=e.verified;rec['edits']=e.logs;rec['final'],_=e.observe(out/'final.png');rec['actualWorkWallMs']=ms(now()-st)
        rec['actualFirstInputFromTrialMs']=next((ms(z['actualFirstInputNs']-st) for z in e.logs if 'actualFirstInputNs' in z),None)
        ss=now();rec['actualNativeArtifact']=h.save_native(out/'final.drawio',obs);rec['artifactSaveMs']=ms(now()-ss);rec['status']='completed_trial'
    except Exception as ex:
        rec.update(status='incomplete_trial',failureType=type(ex).__name__,failureReason=str(ex)[:180] if isinstance(ex,(ValueError,AssertionError,RuntimeError)) else type(ex).__name__)
        if e:rec.update(edits=e.logs,actualPhysicalOperationsStarted=e.starts,actualUndoKeys=e.undos,verifiedEdits=e.verified,actualWorkWallMs=ms(now()-st))
        try:h.capture(out/'incomplete.png')
        except Exception:pass
    finally:
        if future is not None:
            # Never leave a live request running or hide its usage on a fault.
            try:
                call=future.result();rec['modelCalls'].append(call);response_ops(call,reg,abort)
            except Exception:pass
        if pool:pool.shutdown()
        rec['externalPageNetworkBlockedRequests']=h.blocked;rec['actualTotalWallMs']=ms(now()-st);rec['actualApiCalls']=rt.calls-rec['initialApiCount']
        try:rec['actualUncutVideo']=h.finish_trial()
        except Exception as ex:rec['videoFailureType']=type(ex).__name__
        write(out/'trial.json',rec)
    print(t['id'],mode,rec['status'],'calls',rec['actualApiCalls'],'verified',rec.get('verifiedEdits'),'overlap_ms',sum(x['actualWallOverlapMs'] for x in rec['concurrentWork']),'reason',rec.get('reason',rec.get('failureType')),flush=True)
    return rec

def main(path):
    reg=read(REG);assert digest(D/'tasks.json')==reg['authorTasksSha256'];assert digest(D/'AUTHOR_FREEZE.sha256')==reg['authorManifestSha256'];tasks={t['id']:t for t in read(D/'tasks.json')['tasks']};assert len(tasks)==4
    out=Path(path);out.mkdir(exist_ok=False,parents=True)
    base=os.environ.get('FOVEA_API_BASE') or getpass.getpass('Authorized loopback base (hidden): ');model=os.environ.get('FOVEA_API_MODEL') or getpass.getpass('Exact requested model ID (hidden): ');key=os.environ.get('FOVEA_API_KEY') or getpass.getpass('Credential (hidden): ');rt=ApiRuntime(base,model,key,PUBLIC,effort='max');ident=rt.identify();print('Exact authorized model available',ident.get('listedExactRequestedModel'),flush=True)
    rows=[];abort={'transportErrors':0,'stop':False};h=None;deadline=now()+reg['maxTrialSequenceSeconds']*10**9
    try:
        if ident.get('listedExactRequestedModel') is True:h=RecordedBoardHost();obs=GraphObserver()
        for item in reg['taskOrder']:
            for mode in item['modeOrder']:
                id=item['taskId']
                if h is None or abort['stop'] or deadline-now()<8e9 or rt.calls>=reg['maxActualModelCalls']:
                    rows.append({'taskId':id,'mode':mode,'status':'not_run','reason':'model_unavailable_or_frozen_global_budget_or_transport_stop'});continue
                p=out/id/mode;r=run_trial(h,obs,rt,reg,tasks[id],mode,p,deadline,abort);rows.append({'taskId':id,'mode':mode,'status':r['status'],'trialSha256':digest(p/'trial.json'),'actualApiCalls':r['actualApiCalls']})
    finally:
        if h:h.close()
        write(out/'run-lock.json',{'schema':'diagram31-frozen-actual-run-lock','registrationSha256':digest(REG),'rubricOpened':False,'actualExactModelIdentification':ident,'actualCalls':rt.calls,'plannedTrials':8,'trials':rows,'actualGlobalTransportErrors':abort['transportErrors'],'actualNativeSharedDesktopInput':0,'actualThirdPartyUIOnly':True,'allTrialRecordsFrozen':True});print('ACTUAL RUN LOCK',digest(out/'run-lock.json'),'calls',rt.calls,'recorded trials',sum(x['status']!='not_run' for x in rows),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();main(a.output)
