"""Actual matched model plans and screenshot-only execution. No rubric or author source import."""
import argparse,os,getpass,hashlib,json,time
from pathlib import Path
from .host import BoardHost,ROOT
from .vision import Observer
from .executor import Executor,now,ms,equivalent
from sheet_lab.api_runtime import ApiRuntime
D=ROOT/'docs/diagram30';REG=D/'registration.json';PUBLIC='deepseek-v4.1-flash-1214 max'
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,o):Path(p).write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
def read(p):return json.loads(Path(p).read_bytes())
BASE='''You are a capable visual diagram editor. Follow the current user request using only the provided current screenshot-derived observation. The page visual coordinate system is 900 x 550 document units; the screenshot bounds and documentCenter positions are actually measured from pixels. Objects are existing editable rectangular cards or wide fixed headers. Do not modify headings, fixed cards, labels, size, color; do not add/delete anything. Respect explicit task scope, ordering, grouping and preservation. All moves must be feasible, non-overlapping, entirely inside page, using exact OCR labels. Account for other cards' current positions as well as destinations of prior planned moves. You can globally plan ALL required moves in a single block up to seven; do not intentionally restrict yourself to one. You should reason fully. Do not output prose or code. Respond with JSON object exactly {"moves":[...]} only. If task already complete or cancelled, output {"moves":[]}.'''
def model_prompt(mode):return BASE+(' Each move is {"label":"exact visible label","from":[screenX,screenY],"to":[screenX,screenY]}. Compute concrete CURRENT SCREEN pixel source and destination centers from the measured page and visible labels. You may plan full coordinate blocks, including updates you can predict from earlier actions. Each source point must lie well inside the source card in the expected current screen.' if mode=='direct_coordinates' else ' Each move is {"label":"exact visible label","targetDocumentCenter":[x,y]}. Specify desired center of that card in document units [0..900,0..550], interpreted from the measured visible page. The executor resolves exact current visible source and maps the desired document point to screen. Plan full set of relationships/group placement in one bounded block.')
def parse(answer,maxmoves):
 s=answer.strip()
 if s.startswith('```') and s.endswith('```'):
  s=s.split('\n',1)[1].rsplit('```',1)[0].strip()
 o=json.loads(s);assert isinstance(o,dict) and set(o)=={'moves'} and isinstance(o['moves'],list) and len(o['moves'])<=maxmoves
 return o['moves']
def public_scene(scene):
 return {k:scene[k] for k in ('pageBox','pageSizeDocument','visibleObjects','allVisibleLabelsUniqueReadable')}
def run_trial(h,v,rt,reg,task,mode,out,deadline,abort):
 out.mkdir(exist_ok=False,parents=True);st=now();rec={'taskId':task['id'],'mode':mode,'starterSha256':task['starterSha256'],'publicModel':PUBLIC,'modelCalls':[],'actualEventReceiptAndRevocations':[],'edits':[],'status':'in_progress','actualNativeSharedDesktopInput':0,'actualInitialApiCallCount':rt.calls,'rubricOpened':False,'modelInputOnlyCurrentVisiblePixelsSummary':True};e=None
 try:
  p=ROOT/task['starter'];assert digest(p)==task['starterSha256'];h.launch(p);e=Executor(h,v,out);scene=e.observe(out/'initial.png');rec['initial']=scene;rec['setupWallMs']=ms(now()-st)
  if not scene['allVisibleLabelsUniqueReadable']:raise RuntimeError('Initial visible object labels not all readable/unique')
  latest=task['instruction'];revision=False;failure=None;to_end=False
  while len(rec['modelCalls'])<reg['maxCallsPerTrial'] and not e.revoked and not to_end and e.actual_pointer_drags<reg['maxPointerDragAttemptsPerTrial']:
   remaining=(deadline-now())/1e9
   if remaining<8 or rt.calls>=reg['maxActualModelCalls']:rec['reason']='global_actual_wall_or_model_call_budget';break
   if abort['stop']:rec['reason']='global_model_transport_stop';break
   current=e.observe();assert current['allVisibleLabelsUniqueReadable'];payload={'initialUserRequest':task['instruction'],'currentUserRequest':latest,'currentGoalVersion':e.version,'explicitOnlyVisibleLabel':e.allowed_label,'alreadyVerifiedEdits':[{'label':x.get('sourceLabel'),'finalDocumentCenter':x.get('actualVisibleTargetDocumentCenter')} for x in e.logs if x.get('ok')],'lastGuardFailure':failure,'observation':public_scene(current)}
   model_started=now();answer=rt.infer(model_prompt(mode),json.dumps(payload,ensure_ascii=False),timeout=max(5,min(reg['maxModelSeconds'],remaining-2)),max_tokens=reg['completionBudget']);call={'requestMode':mode,'goalVersion':e.version,'actualStartedNs':model_started,'actualCompletedNs':now(),'actualObservationSha256':current['actualRgbSha256'],'actualInputVisibleSummary':payload,'response':answer};rec['modelCalls'].append(call);version=e.version
   if answer.get('finish')=='transport_error':
    abort['transportErrors']+=1
    if answer.get('httpStatus') in (401,403,429) or abort['transportErrors']>=2:abort['stop']=True
    rec['reason']='real_model_transport_error';break
   try:moves=parse(answer.get('raw',''),reg['maxMovesPerBlock']);call['parsedMoves']=moves;call['parseOk']=True
   except (ValueError,AssertionError,IndexError) as ex:call['parseOk']=False;failure='Model did not return valid bounded typed JSON; return one corrected block.';rec['reason']='invalid_actual_model_output';continue
   if not moves:rec['reason']='model_returned_empty_block';break
   need_replan=False
   for i,cmd in enumerate(moves):
    if now()>=deadline or e.actual_pointer_drags>=reg['maxPointerDragAttemptsPerTrial']:rec['reason']='actual_wall_or_pointer_attempt_budget';to_end=True;break
    z=e.perform(cmd,mode,version);rec['edits']=e.logs
    if not z['ok']:
     failure=z.get('reason','visible verification failure');call['discardedAfterFailedGuard']=len(moves)-i-1;need_replan=not e.revoked;rec['reason']='guard_denied_or_unverified_actual_edit';break
    if task.get('revision') and not revision and e.verified_edits==task['revision']['afterVerifiedEdits']:
     latest=task['revision']['message'];revision=True;change=e.revise(latest,z['after']);change['discardedOldBlockMoves']=len(moves)-i-1;rec['actualEventReceiptAndRevocations'].append(change);call['discardedByRevision']=len(moves)-i-1;need_replan=not e.revoked;rec['reason']='user_scope_cancel' if e.revoked else 'user_correction_requires_new_plan';break
    if e.revoked:call['discardedAfterExplicitOnlyScopeComplete']=len(moves)-i-1;rec['reason']='explicit_current_only_scope_complete';to_end=True;break
   else:rec['reason']='actual_model_block_exhausted';to_end=True
   if not need_replan:break
  rec['apiBudgetUsed']=len(rec['modelCalls']);rec['actualPointerDrags']=e.actual_pointer_drags;rec['actualUndoKeys']=e.actual_undos;rec['verifiedEdits']=e.verified_edits;rec['revokedAtFinish']=e.revoked;rec['edits']=e.logs;rec['final']=e.observe(out/'final.png');rec['actualWorkWallMs']=ms(now()-st);rec['actualFirstInputFromTrialMs']=next((ms(x['actualFirstInputNs']-st) for x in e.logs if x.get('actualFirstInputNs')),None);rec['actualFirstInputFromAfterSetupMs']=next((ms(x['actualFirstInputNs']-e.start) for x in e.logs if x.get('actualFirstInputNs')),None)
  save_st=now();rec['actualNativeArtifact']=h.save_native(out/'final.drawio',v);rec['artifactSaveMs']=ms(now()-save_st);rec['status']='completed_trial'
 except Exception as ex:
  rec['failureType']=type(ex).__name__;rec['failureReason']=str(ex)[:130] if isinstance(ex,(RuntimeError,AssertionError,ValueError)) else type(ex).__name__;rec['status']='incomplete_trial'
  if e:
   rec['edits']=e.logs;rec['actualPointerDrags']=e.actual_pointer_drags;rec['actualUndoKeys']=e.actual_undos;rec['verifiedEdits']=e.verified_edits;rec['actualWorkWallMs']=ms(now()-st)
  try:h.capture(out/'incomplete.png')
  except Exception:pass
 finally:rec['externalPageNetworkBlockedRequests']=h.blocked;rec['actualTotalWallMs']=ms(now()-st);rec['actualApiCalls']=rt.calls-rec['actualInitialApiCallCount'];write(out/'trial.json',rec)
 print(task['id'],mode,rec['status'],'model calls',rec['actualApiCalls'],'verified edits',rec.get('verifiedEdits',0),'reason',rec.get('reason',rec.get('failureType')),flush=True);return rec

def main(output):
 reg=read(REG);assert digest(D/'tasks.json')==reg['authorTasksSha256'];tasks={x['id']:x for x in read(D/'tasks.json')['tasks']};output=Path(output);output.mkdir(exist_ok=False,parents=True)
 b=os.environ.get('FOVEA_API_BASE') or getpass.getpass('Authorized loopback base (hidden): ');m=os.environ.get('FOVEA_API_MODEL') or getpass.getpass('Exact requested model identifier (hidden): ');k=os.environ.get('FOVEA_API_KEY') or getpass.getpass('Credential (hidden): ');rt=ApiRuntime(b,m,k,PUBLIC,effort='max');ident=rt.identify();print('Exact authorized model available',ident.get('listedExactRequestedModel'),flush=True)
 if ident.get('listedExactRequestedModel') is not True:write(output/'run-lock.json',{'actualExactModelIdentification':ident,'actualCalls':0,'plannedTrials':12,'completedTrials':[],'reason':'ExactModelUnavailable','rubricOpened':False});return
 deadline=now()+reg['maxTrialSequenceSeconds']*10**9;abort={'transportErrors':0,'stop':False};rows=[];h=None
 try:
  h=BoardHost();v=Observer()
  for item in reg['taskOrder']:
   for mode in item['modeOrder']:
    if abort['stop'] or deadline-now()<8_000_000_000 or rt.calls>=reg['maxActualModelCalls']:
     rows.append({'taskId':item['taskId'],'mode':mode,'status':'not_run','reason':'global_actual_budget_or_transport_stop'});continue
    p=output/item['taskId']/mode;rec=run_trial(h,v,rt,reg,tasks[item['taskId']],mode,p,deadline,abort);rows.append({'taskId':item['taskId'],'mode':mode,'status':rec['status'],'trialSha256':digest(p/'trial.json'),'actualApiCalls':rec['actualApiCalls']})
 finally:
  if h:h.close()
  write(output/'run-lock.json',{'schema':'diagram30-immutable-actual-run-lock','registrationSha256':digest(REG),'actualExactModelIdentification':ident,'actualCalls':rt.calls,'plannedTrials':12,'trials':rows,'actualGlobalTransportErrors':abort['transportErrors'],'rubricOpened':False,'actualNativeSharedDesktopInput':0,'actualThirdPartyUIOnly':True});print('ACTUAL RUN LOCK',digest(output/'run-lock.json'),'actual calls',rt.calls,'actual trial records',len([x for x in rows if x['status']!='not_run']),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();main(a.output)
