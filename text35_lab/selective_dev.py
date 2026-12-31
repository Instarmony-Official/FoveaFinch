"""Bounded developer-only scheduler diagnostic.
Human/developer visible seed, another native node moved by ordinary input.
Fast shadow ROI proof and separate sparse full native OCR job, no AI or agent actions.
"""
import asyncio,json,math,psutil,threading,time
from pathlib import Path
import numpy as np
from .draw_stream import ROOT,DrawStream,draw_session,decode,ns,sha
from .region_graph import RegionGraph
from anchor_lab.geometry05 import propose
from anchor_lab.roi06 import ForegroundRoiTracker
from anchor_lab.tracker03 import IdentityLease
from .graph import ms
from .run import DOC,write
SCOPE=[231,102,1297,969]
# Manually selected from actual visible developer setup image, not XML/evaluator.
SEED=[825,235]
DRAG_START=[470,350];DRAG_END=[635,460]
def semantic(observer,rgb,frame):
 start=ns();scene=observer.observe(rgb,SCOPE,['Data Source','Ocean Output','Forest Branch']);end=ns()
 return {'sourceSeq':frame['seq'],'sourceReceiptNs':frame['receiptNs'],'actualStartNs':start,'actualEndNs':end,'actualWallMs':(end-start)/1e6,'currentVisibleLabels':[v['label'] for v in scene['visibleObjects'] if v['label']],'newOCRInputs':scene['actualNewOCRInputs'],'cacheHits':scene['exactGlyphCacheHits']}
async def developer_drag(page):
 first=ns();await page.mouse.move(*DRAG_START);await page.mouse.down()
 try:
  for i in range(1,100):
   f=i/99;x=DRAG_START[0]+(DRAG_END[0]-DRAG_START[0])*f;y=DRAG_START[1]+(DRAG_END[1]-DRAG_START[1])*f
   await page.mouse.move(x,y);await asyncio.sleep(.012)
 finally:await page.mouse.up()
 return {'developerOnly':True,'startedNs':first,'endedNs':ns(),'visibleDragStart':DRAG_START,'visibleDragEnd':DRAG_END}
async def trial(i,out):
 # Actual independent browser session, no formal task starter or expected answer accessed.
 async with draw_session() as (ctx,page,blocked,errors):
  proc=psutil.Process();c0=proc.cpu_times();peak=proc.memory_info().rss
  o=RegionGraph(targeted=True,complete_verification=True)
  s=DrawStream(ctx,page);await s.start()
  rows=[];jobs=[];pending=None;last_job=0;revoke_ns=None;revoked=False;seen=set();saved=[]
  try:
   # Static original editor does not necessarily emit a screencast event.
   # A real native PNG screenshot is the explicit seed, not a fabricated stream frame.
   import io
   from PIL import Image
   raw=await page.screenshot(type='png');first={'seq':s.seq,'receiptNs':ns(),'raw':raw};im=Image.open(io.BytesIO(raw)).convert('RGB');arr=np.array(im);im.save(out/(f'run{i}-seed.png'))
   t=ns();g,why=propose(arr,SEED);geometry_ms=ms(t)
   if g is None:raise RuntimeError('Human seed geometry not verified')
   tr=ForegroundRoiTracker(arr,g,0.,lease=IdentityLease())
   if tr.closed:raise RuntimeError('Initial foreground current evidence failed')
   first_point=list(SEED);initial_box=list(g.box)
   native_start=ns();after=first['seq'];drag=asyncio.create_task(developer_drag(page))
   # 2.3s inside existing 2.8s lease age. External explicit developer revoke at 1.65s,
   # do not expose a permission outside this shadow diagnostic.
   while ns()-native_start<2_300_000_000:
    f=await s.next(after,.08)
    if pending and pending.done():
     j=await pending;j['observedReturnNs']=ns();j['resultAgeAtReturnMs']=(j['observedReturnNs']-j['sourceReceiptNs'])/1e6
     j['eligibleOnlyByAge']=j['resultAgeAtReturnMs']<=100;j['authorizedInput']=False;jobs.append(j);pending=None
    if f is None:continue
    after=f['seq'];arr=np.array(decode(f));dig=sha(arr.tobytes());fresh=dig not in seen;seen.add(dig)
    now=ns()
    if not revoked and now-native_start>=1_650_000_000:
     revoke_ns=now;tr.withdraw('explicit_developer_revocation');revoked=True
    st=ns();elapsed=(f['receiptNs']-first['receiptNs'])/1e6
    if revoked:estimate,reason=None,'explicit_revoke_hold'
    else:estimate,reason=tr.update(arr,elapsed,deadline_ns=f['receiptNs']+100_000_000)
    finish=ns()
    rows.append({'seq':f['seq'],'receiptNs':f['receiptNs'],'rgbSha256':dig,'distinctRGB':fresh,'actualProofStartNs':st,'actualProofEndNs':finish,'actualProofComputeMs':(finish-st)/1e6,'actualReceiptToProofMs':(finish-f['receiptNs'])/1e6,'actualROIBox':list(estimate.box) if estimate else None,'reason':reason,'revoked':revoked,'actualAgentInput':False})
    if pending is None and now-last_job>=450_000_000:
     last_job=now;pending=asyncio.create_task(asyncio.to_thread(semantic,o,arr.copy(),dict(f)))
    if not saved or len(saved)<4 and now-saved[-1]['atNs']>500_000_000:
     name=f'run{i}-visible-{len(saved)}.png';Image.fromarray(arr).save(out/name);saved.append({'path':name,'atNs':now,'frameSeq':f['seq'],'frameSha':dig})
    peak=max(peak,proc.memory_info().rss)
   ended=ns()
   drag_meta=await asyncio.wait_for(drag,timeout=3)
   if pending:
    j=await pending;j['observedReturnNs']=ns();j['resultAgeAtReturnMs']=(j['observedReturnNs']-j['sourceReceiptNs'])/1e6;j['eligibleOnlyByAge']=False;j['authorizedInput']=False;jobs.append(j)
  finally:await s.close()
  sec=(ended-native_start)/1e9;c1=proc.cpu_times()
  overlap=[r for r in rows if any(r['actualProofStartNs']<j['actualEndNs'] and r['actualProofEndNs']>j['actualStartNs'] for j in jobs)]
  pre=[r for r in rows if not r['revoked']];post=[r for r in rows if r['revoked']]
  pct=lambda a,p:float(np.percentile(a,p)) if a else None
  return {'run':i,'developerExplicitSeedPoint':first_point,'actualInitialPointGeometryMs':geometry_ms,'actualInitialBox':initial_box,'actualInitialReason':why,'actualColdSemanticInitMs':o.initMs,'actualDurationSec':sec,'actualDistinctRGB':len(seen),'actualDistinctRGBHz':len(seen)/sec,'actualConsumedFrames':len(rows),'actualProofP95Ms':pct([r['actualReceiptToProofMs'] for r in rows],95),'actualROIComputeP95Ms':pct([r['actualProofComputeMs'] for r in rows],95),'actualPreRevocationFrames':len(pre),'actualPreRevocationProofs':sum(r['actualROIBox'] is not None for r in pre),'actualRevokeNs':revoke_ns,'actualPostRevocationFrames':len(post),'actualForbiddenPostRevocationCandidates':sum(r['actualROIBox'] is not None for r in post),'actualConcurrentProofsDuringSemanticJob':len(overlap),'actualSemanticJobs':jobs,'actualAck':s.ack,'sourceEvents':s.seq,'overflow':s.overflow,'ackErrors':s.errors,'blockedNetwork':len(blocked),'pageErrors':errors,'actualProcessCpuSeconds':(c1.user+c1.system)-(c0.user+c0.system),'actualObservedPeakProcessRssMiB':peak/1048576,'developerActualVisibleDrag':drag_meta,'savedFrames':saved,'actualFrames':rows,'actualModelCalls':0,'actualAgentActions':0,'notFormalOutcome':True}
async def main():
 out=ROOT/'proof/text35-selective';out.mkdir(exist_ok=True,parents=True)
 rows=[]
 for i in (3,4):
  try:r=await trial(i,out)
  except Exception as e:r={'run':i,'failure':type(e).__name__,'detail':str(e)[:140],'actualModelCalls':0,'actualAgentActions':0,'notFormalOutcome':True}
  rows.append(r);print({k:v for k,v in r.items() if k not in ('actualFrames','savedFrames','actualSemanticJobs')},flush=True)
 write(DOC/'results/selective-dev-recovery.json',{'schema':'text35-selective-shadow-developer-v1','explicitHumanSeedDevelopmentOnly':True,'noFormalGateOverride':True,'runs':rows})
if __name__=='__main__':asyncio.run(main())
