"""Independent Stage34 official posthoc scorer; never read by controller.

Usage: python -m arena34_lab.score_official --study-dir proof/arena34-formal
Requires parent-created finished STUDY-LOCK with exact byte hashes. No scorer
input is exposed to policy; only genuine downloaded native scores are reported.
"""
from pathlib import Path
from collections import Counter
import argparse,datetime,hashlib,json,math,re,statistics
from .host import REV
from .official_export import validate_native

STRATEGIES=('direct_blocking','direct_async','layered_async')
TASKS=('A1','A2','C2')
CONTROLLER_COMMIT='286dac8b70a99132f4a85addcc71824301b4faf3'
README='Pinned MiniSkydive/Skydive-Arena README.md: original programmatic task score normalized to 1,000 points; A1 10 progressive rounds; A2 continuous ladder. No leaderboard values used as substitute.'

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()
def require(c,m):
 if not c:raise ValueError(m)
def integer(x):return isinstance(x,int) and not isinstance(x,bool)
def number(x):return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
def validns(x):return integer(x) and x>=0
def pctl(xs,p):
 if not xs:return None
 s=sorted(xs);i=(len(s)-1)*p;k=int(i);f=i-k
 return s[k]*(1-f)+s[min(k+1,len(s)-1)]*f

def verify_lock(root):
 root=root.resolve();lp=root/'STUDY-LOCK.json';require(lp.is_file(),'Whole-study lock missing; do not score')
 lock=read(lp)
 require(lock.get('schema')=='arena34-study-lock-v1','Unknown whole-study lock schema')
 require(lock.get('allPlannedRowsRetained') is True and bool(lock.get('lockedUtc')),'Whole study not explicitly finalized')
 require(lock.get('controllerFreezeCommit')==CONTROLLER_COMMIT,'Unexpected controller freeze commit')
 require(bool(re.fullmatch('[0-9a-f]{64}',str(lock.get('protocolSha256','')))),'Missing protocol hash')
 rows=lock.get('files');require(isinstance(rows,list) and rows,'Lock file inventory absent')
 files={}
 for item in rows:
  require(isinstance(item,dict),'Malformed lock item');name=item.get('path');h=item.get('sha256');size=item.get('bytes')
  require(isinstance(name,str) and name and '\\' not in name and not Path(name).is_absolute() and ':' not in name and '..' not in Path(name).parts,'Unsafe locked relative path')
  p=(root/name).resolve();require(p.is_relative_to(root) and p.is_file() and not p.is_symlink(),'Locked file missing/outside scope')
  require(name not in files and integer(size) and size>=0 and p.stat().st_size==size,'Lock file inventory size/duplicate mismatch: '+name)
  require(bool(re.fullmatch('[0-9a-f]{64}',str(h))) and sha(p)==h,'Locked byte hash mismatch: '+name)
  files[name]=p
 require('manifest.json' in files,'Manifest must be hashed')
 return lock,files,sha(lp)

def tokens(calls,key):
 vals=[r.get(key) for r in calls]
 known=[v for v in vals if integer(v) and v>=0]
 return dict(total=sum(known) if len(known)==len(vals) else None,knownSubtotal=sum(known),knownCalls=len(known),unknownCalls=len(vals)-len(known))

def compute_controller(c):
 calls=c.get('modelRequests');acts=c.get('actualPhysicalInputEvents')
 require(isinstance(calls,list) and all(isinstance(r,dict) for r in calls),'Missing controller call records')
 require(isinstance(acts,list) and all(isinstance(r,dict) for r in acts),'Missing controller physical event records')
 a=c.get('actualNativeStartNs');b=c.get('actualNativeEndNs')
 native=(b-a)/1e9 if validns(a) and validns(b) and b>=a else None
 spans=[(r['actualStartNs'],r['actualEndNs']) for r in calls if validns(r.get('actualStartNs')) and validns(r.get('actualEndNs')) and r['actualEndNs']>=r['actualStartNs']]
 lat=[(y-x)/1e6 for x,y in spans]
 success=[];intervals=[];overlap=[];pending=[];completion_overlap=[];overlap_ms=0.0
 for r in acts:
  s=r.get('admittedNs');ret=r.get('actualInputReturnedNs');end=r.get('actualCompletionNs')
  # Requires actual physical input returned from the native dispatch, not only proposal or admission.
  if r.get('success') is not True or not validns(s) or not validns(ret) or ret<s:continue
  if native is not None and not (a<=s<=ret<=b):continue
  success.append(r)
  e=end if validns(end) and end>=ret and (native is None or end<=b) else ret
  intervals.append((s,e))
  real=[(max(s,x),min(ret,y)) for x,y in spans if min(ret,y)>max(s,x)]
  if real:
   overlap.append(r.get('serial'))
   # Merge intersecting request intervals; avoid double-counting physical wall time.
   merged=[]
   for x,y in sorted(real):
    if merged and x<=merged[-1][1]:merged[-1]=(merged[-1][0],max(y,merged[-1][1]))
    else:merged.append((x,y))
   overlap_ms+=sum(y-x for x,y in merged)/1e6
  if any(min(e,y)>max(s,x) for x,y in spans):completion_overlap.append(r.get('serial'))
  if r.get('actualPlannerPendingAtAdmission') is True:pending.append(r.get('serial'))
 return dict(nativeWallSeconds=native,reportedNativeClockWallSec=c.get('nativeClockWallSec'),modelRequests=len(calls),transportErrorCalls=sum(r.get('finish')=='transport_error' for r in calls),transportErrorTypes=sorted({str(r.get('errorType')) for r in calls if r.get('finish')=='transport_error' and r.get('errorType')}),actualStartButtonClicks=c.get('actualStartButtonClicks'),actualResultExported=c.get('actualResultExported'),requestsWithMeasuredWallInterval=len(spans),requestWallP50Ms=pctl(lat,.5),requestWallP95Ms=pctl(lat,.95),inputTokens=tokens(calls,'inputTokens'),outputTokens=tokens(calls,'outputTokens'),reasoningReturnedCalls=sum(bool(r.get('reasoningReturned')) for r in calls),physicalInputRecords=len(acts),actualSuccessfulPhysicalMacros=len(success),physicalMacroFailuresOrUnverified=len(acts)-len(success),successfulMacrosWithRealPendingOverlap=len(overlap),actualPendingOverlapSerials=overlap,physicalMacroPlannerWallOverlapMs=overlap_ms,successfulMacrosWithCompletionInclusiveOverlap=len(completion_overlap),completionInclusiveOverlapSerials=completion_overlap,successfulMacrosMarkedPendingAtAdmission=len(pending),markedPendingSerials=pending,actualDistinctDecodedFrames=c.get('actualDistinctDecodedFrames'),actualConsumedFrames=c.get('actualConsumedFrames'),sourceEvents=c.get('sourceEvents'),actualPolicyComputeP50Ms=c.get('actualPolicyComputeP50Ms'),actualPolicyComputeP95Ms=c.get('actualPolicyComputeP95Ms'),actualFirstInputFromNativeStartMs=c.get('actualFirstInputFromNativeStartMs'),actualGuardDenials=c.get('actualGuardDenials'),nativeTerminalCueDetected=c.get('nativeTerminalCueDetected'))
def digest_seed(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode()).hexdigest()

def native_score(task,d):
 validate_native(task,d)
 if task=='A2':
  rows=d['rounds'];require(all(r.get('voided') is False for r in rows),'Native A2 contains voided or unknown-validity round')
  require(d.get('valid')==5,'A2 native valid round count is not 5')
  value=d.get('average');require(number(value) and 0<=value<=1000,'Missing or out-of-range A2 native average')
  return dict(officialScore=value,scoreField='average',roundCount=5,validRounds=5,passedRounds=d.get('passed'),perRoundQuality=[dict(level=r['level'],score=r.get('score'),passed=r.get('pass'),metrics=r.get('metrics')) for r in rows],seedDigest=digest_seed([d['seed'],[(r['level'],r['seed']) for r in rows]]))
 if task=='A1':
  rows=d['rounds'];summary=d['summary'];value=d.get('score')
  require(number(value) and 0<=value<=1000 and summary.get('score')==value,'A1 native score absent/out of range or summary mismatch')
  for r in rows:
   require(isinstance(r.get('correct'),bool) and isinstance(r.get('outcome'),str) and bool(r['outcome']),'A1 round result status missing')
   require(r['outcome'].lower() not in ('void','voided','invalid','aborted','quit','cancelled','canceled') and r.get('voided') is not True,'A1 native round explicitly invalid/incomplete')
   require(isinstance(r.get('flags'),list),'A1 native round flags missing')
   require(isinstance(r.get('score'),dict) and number(r.get('points')) and number(r['score'].get('weight')) and 0<=r['points']<=r['score']['weight'],'A1 native round point data invalid')
   require(r['score'].get('points')==r['points'],'A1 native round score/points mismatch')
  require(sum(r['score']['weight'] for r in rows)==1000,'A1 native ladder weights do not sum to benchmark scale')
  return dict(officialScore=value,scoreField='score',roundCount=10,validRounds=10,correctRounds=summary.get('correct'),accuracy=summary.get('acc'),medianNativePickMs=summary.get('medianRtMs'),nativePointerFollow=summary.get('follow'),nativeHighest=summary.get('highest'),earlyClicks=summary.get('earlyClicks'),nativeFlags=summary.get('flags'),perLevelQuality=summary.get('perLevel'),perRoundQuality=[dict(index=r['idx'],level=r['level'],outcome=r['outcome'],correct=r['correct'],points=r['points'],score=r['score'],rtMs=r.get('rtMs'),follow=r.get('follow'),earlyClicks=r.get('earlyClicks'),flags=r['flags']) for r in rows],seedDigest=digest_seed([d['seedBase'],d['fingerprint'],[(r['idx'],r['level'],r['seed'],r['scriptHash']) for r in rows]]))
 raise ValueError('Native task schema not yet admitted')

def main(study_dir,out=None):
 root=Path(study_dir).resolve();lock,files,locksha=verify_lock(root);m=read(files['manifest.json'])
 require(bool(m.get('formalFinishUtc')) and 'stopReason' in m,'Manifest is not finished')
 require(m.get('sourceRevision')==REV,'Native pinned source revision mismatch')
 plan=m.get('plannedOrder');runs=m.get('runs');require(isinstance(plan,list) and isinstance(runs,list),'Missing plan/runs')
 expected={(a,b) for a in TASKS for b in STRATEGIES}
 pairs=[(r.get('task'),r.get('strategy')) for r in plan];require(len(pairs)==9 and set(pairs)==expected,'Original nine planned rows not retained')
 by={}
 for r in runs:
  pair=(r.get('task'),r.get('strategy'));require(pair in expected and pair not in by,'Unknown/duplicate run row');by[pair]=r
 outrows=[]
 for p,pair in zip(plan,pairs):
  task,strategy=pair;run=by.get(pair);prefix=f'{task}-{strategy}/';paths={k:files.get(prefix+k) for k in ('trial.json','controller-lock.json','official-result.json','official-export-meta.json')}
  row=dict(task=task,strategy=strategy,plannedStatus=p.get('status'),runStatus=run.get('status') if run else None,status='unrun',reason=None,officialScore=None,controllerMetrics=None,seedDigest=None)
  if not run or (not any(paths.values()) and str(run.get('status','')).lower() in ('unrun','skipped','unsupported','not_run','not_attempted','audio_unavailable','unsupported_audio')):
   require(not any(paths.values()),'Unrun row contains attempted artifacts')
   row['reason']='C2 native audio/evaluator not independently admitted' if task=='C2' else 'No attempted run recorded; study stopReason='+str(m.get('stopReason'));outrows.append(row);continue
  if task=='C2':row['reason']='C2 native audio/evaluator not independently admitted'
  try:
   require(paths['trial.json'] is not None,'Attempted trial record missing')
   trial=read(paths['trial.json']);require((trial.get('task'),trial.get('strategy'))==pair,'Trial identity mismatch')
   if paths['controller-lock.json'] is None:
    # A real first-request failure before native start has no controller lock;
    # retain its locked trial transport metrics but never score it.
    row['controllerMetrics']=compute_controller(trial)
    row['controllerMetrics']['evidenceScope']='whole-study-hashed attempted trial, no controller lock; not native scoring evidence'
    if trial.get('actualStartButtonClicks')==0 and any(r.get('finish')=='transport_error' for r in trial.get('modelRequests',[])):
     types=row['controllerMetrics']['transportErrorTypes']
     raise ValueError('Initial model transport failure before native start ('+', '.join(types or ['unspecified'])+'); no controller lock or native result')
    raise ValueError('Controller lock missing')

   ctrl=read(paths['controller-lock.json']);require((ctrl.get('task'),ctrl.get('strategy'))==pair and bool(ctrl.get('actualRunLockedUtc')),'Controller lock identity/time missing')
   for key in ('modelRequests','actualPhysicalInputEvents','actualNativeStartNs','actualNativeEndNs','nativeTerminalCueDetected','actualRunLockedUtc'):
    require(key in ctrl and key in trial and ctrl[key]==trial[key],'Trial diverges from frozen controller lock: '+key)
   row['controllerMetrics']=compute_controller(ctrl);row['controllerMetrics']['evidenceScope']='whole-study-hashed immutable controller lock'
   require(ctrl.get('nativeTerminalCueDetected') is True,'Controller did not verify native terminal cue')
   require(trial.get('actualResultExported') is True and run.get('nativeExported') is True,'Genuine native result not exported')
   require(paths['official-result.json'] is not None and paths['official-export-meta.json'] is not None,'Native result or export receipt missing')
   receipt=read(paths['official-export-meta.json'])
   require(receipt.get('controllerLocked') is True and receipt.get('task')==task and receipt.get('nativeSha256')==sha(paths['official-result.json']),'Native export receipt/hash mismatch')
   if isinstance(trial.get('nativeExportOutcome'),dict) and 'nativeSha256' in trial['nativeExportOutcome']:
    require(trial['nativeExportOutcome']['nativeSha256']==receipt['nativeSha256'],'Trial/native receipt hash mismatch')
   result=read(paths['official-result.json']);row.update(native_score(task,result));row.update(status='valid_complete',reason=None)
  except (ValueError,KeyError,TypeError,AttributeError) as e:
   row.update(status='incomplete_or_invalid',reason=str(e)[:240])
  row['trialStatus']=trial.get('status') if 'trial' in locals() and isinstance(trial,dict) and trial.get('task')==task and trial.get('strategy')==strategy else None
  if 'trial' in locals():del trial
  outrows.append(row)
 pairings=[]
 for task in TASKS:
  rs=[r for r in outrows if r['task']==task];complete=[r for r in rs if r['status']=='valid_complete'];sd={r['seedDigest'] for r in complete}
  matched=len(complete)==3 and len(sd)==1
  pairings.append(dict(task=task,allThreeValidComplete=len(complete)==3,allThreeSeedMatched=matched,validStrategies=[r['strategy'] for r in complete],scores={r['strategy']:r['officialScore'] for r in complete},pairedDifferences={r['strategy']:r['officialScore']-next(x['officialScore'] for x in complete if x['strategy']=='direct_blocking') for r in complete if r['strategy']!='direct_blocking'} if matched else None))
 result=dict(schema='arena34-official-posthoc-score-v1',createdUtc=datetime.datetime.now(datetime.timezone.utc).isoformat(),studyLockSha256=locksha,manifestSha256=sha(files['manifest.json']),sourceRevision=REV,protocolSha256=lock['protocolSha256'],controllerFreezeCommit=CONTROLLER_COMMIT,officialScoringProvenance=README,plannedRows=len(outrows),statusCounts=dict(Counter(r['status'] for r in outrows)),stopReason=m.get('stopReason'),actualFormalRequestsReserved=m.get('actualFormalRequestsReserved'),formalRequestBudget=m.get('formalRequestBudget'),smokeCallsPreviously=m.get('smokeCallsPreviously'),unknownPrice=m.get('unknownPrice'),rows=outrows,taskPairings=pairings,fullSuiteScore=None,limitations=['Only native explicitly valid complete result scores. No substitute zero, no extrapolation to 13 tasks, no leaderboard ranking.','Seed digests compare genuine native seed metadata without exposing actual seed values.','Physical overlap is positive intersection of measured request wall interval with successful macro admission-to-actual-input-return interval. Completion-inclusive overlap separately reported, pending flag alone is not proof.'])
 out=Path(out) if out else root/'official-scored-final.json';require(not out.exists(),'Refusing to overwrite existing score report');out.write_text(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8');return out
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--study-dir',type=Path,default=Path('proof/arena34-formal'));ap.add_argument('--out',type=Path);a=ap.parse_args();print(main(a.study_dir,a.out))
