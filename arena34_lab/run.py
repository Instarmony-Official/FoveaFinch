"""Native real-time three-arm study. Policy reads screenshots and visible captions only."""
import argparse,asyncio,copy,datetime,gzip,hashlib,io,json,math,os,time,statistics
from pathlib import Path
from urllib.parse import urlsplit
import numpy as np
from PIL import Image
from skydive_lab.api import ScreenApi,PUBLIC_MODEL
from .host import ROOT,REV,W,H,ns,sha,write,browser_session,Stream,rgb,shot
from .preflight import prepare,START
from .perception import Rule,COLORS
from .cue import CueReader
from .contract import SCHEMA,parse
from .guard import Gate,Ticket
from .model_smoke import config

# Identical public visible rules, no answer/seed or policy coordinates.
RULES={
 'A1':'Official visible Agent prompt: start once, remember which visible cup hides the pearl during the reveal, continuously follow that exact object through the shuffle, never click until the visible pick cue, then pick the correct cup(s) within 15 seconds; rounds advance naturally, stop at results. Later levels may have multiple pearls. Use only visible input. Developer-observed caption-only labels available for matching: Get ready; Watch the pearl; Keep tracking...; Pick the cup! (same style, unknown variants HOLD). The independent template references contain exclusively HUD text. For that visible centrally positioned caption the adapter crop is [420,55,860,155], broad enough to validate actual stable label pixels. No fixed seed or solution.',
 'A2':'Official visible Agent prompt: the penguin moves right; draw bank-to-bank bridges toward the igloo. Flat bridges work; when collecting visible fish make an early upward arc just below them. From L3 protect against falling ice by drawing across the visible orange line above the penguin. Ink is finite; follow the visible guide when present. Use ordinary screen/mouse/keyboard and natural clock. The generic executor provides current visible trace/line geometry, not a game-specific solution.'
}
CANVAS={'A1':[60,188,1220,609],'A2':[30,105,1250,685]}
CAP={'A1':{'calls':1,'seconds':340,'actions':24},'A2':{'calls':2,'seconds':480,'actions':60}}
ORDER=[('A2','direct_blocking'),('A2','layered_async'),('A2','direct_async'),('A1','direct_async'),('A1','direct_blocking'),('A1','layered_async')]
TOTAL_BUDGET=11 # one earlier smoke means stage maximum 12 total actual inference requests
COMPLETION=16384
REQUEST_SECONDS=110
REPLAN_SEC=6.0
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def atomic(p,d):
 p=Path(p);tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(d,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8');tmp.replace(p)
def same_candidate(a,b):
 if a['action']!=b['action'] or a['proof']['rule']!=b['proof']['rule']:return False
 if a['proof']['rule']=='same_instance_relation':return a['proof']['trackId']==b['proof']['trackId']
 if a['proof']['rule']=='current_line_endpoints':return a['proof']['gapTrackId']==b['proof']['gapTrackId']
 return len(a['args'])==len(b['args']) and math.dist(a['args'][0],b['args'][0])<12 and math.dist(a['args'][-1],b['args'][-1])<12
def planner_call(api,task,im,current=None):
 text=RULES[task]+'\nCanvas action boundary: '+json.dumps(CANVAS[task])+'. Offered generic colors: '+', '.join(sorted(COLORS))+'.'
 text+='\n'+('Current actual game frame while clock runs; update/retain only still legal current-visual rules. Existing validated contract: '+json.dumps(current) if current is not None else 'Current actual prestart screenshot, no knowledge of future layout. Plan general current-pixel predicates for the visible task, not absolute future click locations. 1280×800.')
 s='You are the strong high-level visual planner. Preserve full reasoning effort and reason from the provided real screenshot and user-visible instructions. '+SCHEMA
 x=api.infer_screen(s,text,[im],timeout=REQUEST_SECONDS,max_tokens=COMPLETION,encoding='JPEG');raw=x.get('raw','')
 if raw.strip().startswith('```') and raw.strip().endswith('```'):
  z=raw.strip().splitlines();raw='\n'.join(z[1:-1])
 plan,why=parse(raw,CANVAS[task]) if x.get('finish')=='stop' else (None,x.get('finish','error'))
 # Persist exact normalized contract and sanitized measurement only, never raw backend identity.
 keep={k:x[k] for k in ('finish','elapsedMs','inputTokens','outputTokens','usage','reasoningReturned','httpStatus','errorType','requestedEffort','requestedMaxCompletion','publicModel','imageCount') if k in x}
 keep|={'safeParsedContract':plan,'parseReason':why,'responseContentSha256':sha(x.get('raw','').encode('utf8')),'responseContentChars':len(x.get('raw',''))}
 return keep
class Study:
 def __init__(self,api,out,seconds):
  self.api=api;self.out=out;self.end=ns()+int(seconds*1e9);self.started=ns();self.calls=0;self.stop=None
  self.manifest={'schema':'foveafinch-arena34-v1','sourceRevision':REV,'formalStartUtc':utc(),'publicModel':PUBLIC_MODEL,'smokeCallsPreviously':1,'formalRequestBudget':TOTAL_BUDGET,'stageTotalRequestBudgetIncludingSmoke':12,'actualFormalRequestsReserved':0,'unknownPrice':True,'plannedOrder':[{'task':t,'strategy':m,'status':'unrun'} for t,m in ORDER]+[{'task':'C2','strategy':m,'status':'unrun_audio_isolation_not_verified'} for m in ('direct_blocking','direct_async','layered_async')],'runs':[],'stopReason':None}
  self.save()
 def save(self):atomic(self.out/'manifest.json',self.manifest)
 def call(self,task,im,current=None):
  if self.stop or self.calls>=TOTAL_BUDGET:raise RuntimeError('Model request budget or prior transport failure')
  self.calls+=1;self.manifest['actualFormalRequestsReserved']=self.calls;self.save()
  started=ns()
  async def task_fn():
   r=await asyncio.to_thread(planner_call,self.api,task,im,current);r['actualStartNs']=started;r['actualEndNs']=ns();return r
  return asyncio.create_task(task_fn())
 async def run(self,t,mode,index):
  p=self.out/(t+'-'+mode);p.mkdir(exist_ok=False,parents=True)
  rec={'task':t,'strategy':mode,'actualStartUtc':utc(),'status':'starting','publicModel':PUBLIC_MODEL,'modelRequests':[],'actualActionCap':CAP[t]['actions'],'actualPhysicalInputEvents':[],'nativeClockPreserved':True,'originalViewport':[W,H],'officialAgentMode':True,'actualStartButtonClicks':0,'actualResultExported':False,'policyReadsScore':False,'errorType':None}
  self.manifest['plannedOrder'][index]['status']='attempted';self.save()
  v=p/'recording';v.mkdir()
  try:
   async with browser_session(video_dir=v) as (ctx,page,blocked,errors):
    await prepare(page,t,p);prep=Image.open(p/(t+'-agent-prep.png')).convert('RGB')
    before=np.array(prep)
    # All arms receive exactly actual current prep screenshot; actual prep wait measured.
    f=self.call(t,prep);first=await f;rec['modelRequests'].append(first);rec['initialPrepPlanWaitMs']=first['elapsedMs']
    if first.get('finish')=='transport_error':
     self.stop='real_model_transport_failure';rec['status']='initial_model_transport_failure_no_native_start';return rec
    active=first.get('safeParsedContract') or {'rules':[{'kind':'hold'}],'retain_identical':False}
    reader=CueReader(refs=t=='A1')
    rules=[Rule(x,reader) for x in active['rules']]
    stream=Stream(ctx,page);await stream.start();u=urlsplit(page.url);gate=Gate(page,u.scheme+'://'+u.netloc);pending=None
    src_seq=stream.seq;await page.mouse.click(*START[t]);rec['actualStartButtonClicks']=1;native_start=ns();rec['actualNativeStartNs']=native_start
    after=src_seq;last_end_check=0;requested_replan=False;active_seen=False;queue=[];frame_count=0;distinct=0;last_digest=None;last_snap=0;first_act=None;overlap=[];ended=False;lat=[];source_gaps=[];last_receipt=None;action_limit=CAP[t]['actions'];rule_stats=collections_counter()
    try:
     with gzip.open(p/'frames.jsonl.gz','wt',encoding='utf8',compresslevel=4) as trace:
      while ns()<min(self.end-2_000_000_000,native_start+int(CAP[t]['seconds']*1e9)):
       f=await stream.next(after,.15)
       if f is None:
        if pending and pending.done():pass
        continue
       after=f['seq'];receive=f['receiptNs']
       if receive<native_start:continue
       im=rgb(f);arr=np.array(im);digest=sha(arr.tobytes());frame_count+=1
       if digest!=last_digest:distinct+=1
       last_digest=digest
       if last_receipt is not None:source_gaps.append((receive-last_receipt)/1e6)
       last_receipt=receive
       elapsed=(receive-native_start)/1e9
       if not active_seen:
        z=np.mean(np.abs(arr[200:600,100:1180].astype(np.int16)-before[200:600,100:1180].astype(np.int16)))
        active_seen=bool(z>12.)
       # Terminal cue is visible GUI only. Independent exporter reads no score until locked.
       if ns()-last_end_check>170_000_000 and active_seen:
        last_end_check=ns()
        from .official_export import result_cue
        if result_cue(t,im):
         ended=True;rec['terminalCueReceiptNs']=receive;im.save(p/'terminal.png');break
       if pending and pending.done():
        ret=await pending;rec['modelRequests'].append(ret);pending=None;queue=[]
        if ret.get('finish')=='transport_error':
         self.stop='real_model_transport_failure';rec['errorType']='model_transport_error_during_native_clock'
        nplan=ret.get('safeParsedContract') or {'rules':[{'kind':'hold'}],'retain_identical':False}
        old=rules;rules=[]
        for nr in nplan['rules']:
         prior=next((r for r in old if r.o==nr),None)
         rules.append(prior if prior is not None and nplan['retain_identical'] else Rule(nr,reader))
        active=nplan;gate.version+=1;rec.setdefault('actualRevisionReceiptsNs',[]).append(ns())
       p0=ns()
       proposed=[]
       if active_seen and not self.stop:
        # Comprehensively update all visual rules every fresh frame (not just dispatched rule).
        for i,r in enumerate(rules):
         ps=await asyncio.to_thread(r.propose,arr,f)
         if ps:proposed.append((i,r,ps))
       compute=(ns()-p0)/1e6;lat.append(compute)
       if t=='A2' and not requested_replan and active_seen and elapsed>=REPLAN_SEC and not self.stop:
        requested_replan=True
        # Finite already-admitted candidate block before new deliberation.
        queue=[(r,copy.deepcopy(z)) for i,r,ps in proposed for z in ps][:3]
        pending=self.call(t,im,active);rec['replanRequestedAtNativeSec']=elapsed;rec['priorBlockAtReplanCount']=len(queue)
       chosen=None
       if pending is not None and mode=='direct_blocking':pass
       elif pending is not None and mode=='direct_async':
        for r,old in list(queue):
         possible=[(r,z) for _,rr,ps in proposed if rr is r for z in ps if same_candidate(z,old)]
         if possible:chosen=possible[0];queue.remove((r,old));break
       elif proposed:
        i,r,ps=proposed[0];chosen=(r,ps[0])
       # User goal unchanged while request pending; no new action from stale result.
       # If the actual response has just arrived, cancel continuation before applying new revision.
       if chosen and gate.spent<action_limit and (pending is None or not pending.done()):
        r,z=chosen
        tic=Ticket(gate.version,ns()+450_000_000,frozenset(('click','stroke','move','key')),tuple(CANVAS[t]),action_limit,f['seq'])
        a0=ns();was_pending=pending is not None
        def current():
         return None if pending is not None and pending.done() else stream.latest
        ok=await gate.act(tic,f,z['action'],z['args'],identity=True,current=current)
        if gate.events and gate.events[-1]['admittedNs']>=a0:
         gate.events[-1]['currentPixelProof']=z['proof'];gate.events[-1]['actualPlannerPendingAtAdmission']=was_pending
         if was_pending:overlap.append(gate.events[-1]['serial'])
         if first_act is None:first_act=gate.events[-1]['admittedNs']
        if ok:r.note(z,receive);rule_stats[z['proof']['rule']]=rule_stats.get(z['proof']['rule'],0)+1
       if elapsed-last_snap>=8:
        last_snap=elapsed;im.save(p/('observed-%03d.png'%int(elapsed)))
       trace.write(json.dumps({'seq':f['seq'],'receiptNs':receive,'sourceTimestamp':f['sourceTimestamp'],'jpegSHA':f['jpegSHA'],'rgbSHA':digest,'actualPolicyComputeMs':compute,'proposedCount':sum(len(ps) for _,_,ps in proposed),'plannerPending':pending is not None,'version':gate.version},separators=(',',':'))+'\n')
     rec.update(actualNativeEndNs=ns(),nativeClockWallSec=(ns()-native_start)/1e9,actualDistinctDecodedFrames=distinct,actualConsumedFrames=frame_count,sourceEvents=stream.seq,actualAckCount=stream.acks,ackErrors=stream.ackErrors,streamOverflow=stream.overflow,actualPolicyComputeP50Ms=percent(lat,.5),actualPolicyComputeP95Ms=percent(lat,.95),receiptGapP95Ms=percent(source_gaps,.95),actualPhysicalInputEvents=gate.events,actualGuardDenials=gate.denied,actualFirstInputFromNativeStartMs=(first_act-native_start)/1e6 if first_act else None,actualInputPendingSerials=overlap,actualRuleSuccesses=rule_stats,actualSceneStarted=active_seen,actualCueMatches=reader.used,actualAcquiredRelations=[a for r in rules for a in r.acquired],nativeTerminalCueDetected=ended,actualExternalNetworkBlocked=len(blocked),actualPageErrors=errors)
    finally:
     await gate.cancel();await stream.close();reader.close()
    if pending:
     ret=await pending;ret['discardedAfterNativeStop']=True;rec['modelRequests'].append(ret)
     if ret.get('finish')=='transport_error':self.stop='real_model_transport_failure'
    rec['actualRunLockedUtc']=utc();rec['status']='native_complete_pending_export' if ended else 'native_time_or_stage_bound_no_complete'
    atomic(p/'controller-lock.json',rec)
    if ended:
     from .official_export import export_after_lock
     result=await export_after_lock(t,page,p,controller_locked=True)
     rec['nativeExportOutcome']=result
     rec['actualResultExported']=bool(isinstance(result,dict) and result.get('nativeSha256') and (p/'official-result.json').is_file())
     rec['status']='native_complete' if rec['actualResultExported'] else 'native_complete_export_failed'
    return rec
  except Exception as e:
   rec['status']='trial_error';rec['errorType']=type(e).__name__;return rec
  finally:
   rec['actualFinishUtc']=utc();atomic(p/'trial.json',rec)
 def finish(self):self.manifest['stopReason']=self.stop;self.manifest['formalFinishUtc']=utc();self.manifest['actualFormalRequestsReserved']=self.calls;self.save()
def collections_counter():return {}
def percent(a,p):
 return float(np.quantile(a,p)) if a else None
async def main(out,seconds):
 out=Path(out);out.mkdir(parents=True,exist_ok=False);b,m,k=config();api=ScreenApi(b,m,k,PUBLIC_MODEL,effort='max');s=Study(api,out,seconds)
 try:
  for i,(t,mode) in enumerate(ORDER):
   if s.stop:break
   if s.end-ns()<int((CAP[t]['seconds']+REQUEST_SECONDS+10)*1e9):
    s.stop='insufficient_remaining_budget_for_full_next_trial';break
   print('formal start',t,mode,flush=True);r=await s.run(t,mode,i)
   s.manifest['runs'].append({'task':t,'strategy':mode,'status':r['status'],'modelRequests':len(r['modelRequests']),'actualNativeSeconds':r.get('nativeClockWallSec'),'actualInputCount':len(r.get('actualPhysicalInputEvents',[])),'nativeExported':r['actualResultExported'],'errorType':r.get('errorType')})
   s.manifest['plannedOrder'][i]['status']=r['status'];s.save();print(s.manifest['runs'][-1],flush=True)
 finally:s.finish()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--seconds',type=int,default=2700);a=p.parse_args();assert 60<=a.seconds<=3600;asyncio.run(main(a.output,a.seconds))
