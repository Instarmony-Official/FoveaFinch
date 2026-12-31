"""Actual live A2 current RGB structured digest diagnostic, no game input/model."""
import asyncio,json,statistics,gzip,hashlib
import psutil
import numpy as np
from pathlib import Path
from arena34_lab.host import browser_session,Stream,rgb,ns,sha
from arena34_lab.preflight import prepare,START
from .geometry import gap_candidates,marker_candidates
from .run import DOC,write
GAP={'region':[29,176,1251,685],'surfaceColor':'white','quantifier':'LEFTMOST'}
MARK={'region':[29,176,1251,685],'color':'cyan','minWidth':8,'maxWidth':36,'minHeight':8,'maxHeight':36,'quantifier':'ALL'}
def observe(im,variant):
 t=ns()
 if variant=='v2':
  from .geometry_fast import fast_gap_candidates
  g,gt,s=fast_gap_candidates(im,GAP)
  from .role_geometry import marker_role_candidates
  p,pt=marker_role_candidates(im,MARK|{'shape':'circle','role':'chain_endpoints'})
 else:
  g,gt,s=gap_candidates(im,GAP,refine=True);p,pt=marker_candidates(im,MARK)
 return len(g),len(p),gt or pt,(ns()-t)/1e6
async def main(variant,out):
 if out.exists():raise FileExistsError('Preserve original live diagnostic')
 async with browser_session() as (ctx,page,blocked,errors):
  await prepare(page,'A2')
  s=Stream(ctx,page);await s.start()
  try:
   proc=psutil.Process();c0=proc.cpu_times();peak=proc.memory_info().rss;after=s.seq;await page.mouse.click(*START['A2']);start=ns();rows=[];seen=set();prev=None
   while ns()-start<10_000_000_000:
    f=await s.next(after,.12)
    if f is None:continue
    after=f['seq']
    if f['receiptNs']<start:continue
    begun=ns();a=np.array(rgb(f));d=sha(a.tobytes())
    gaps,marks,truncated,compute=await asyncio.to_thread(observe,a,variant)
    end=ns();peak=max(peak,proc.memory_info().rss);rows.append({'seq':f['seq'],'sourceTimestamp':f['sourceTimestamp'],'receiptNs':f['receiptNs'],'rgbSha256':d,'jpegSha256':f['jpegSHA'],'actualDecodeDigestMs':(end-begun)/1e6,'actualReceiptToDigestMs':(end-f['receiptNs'])/1e6,'computeMs':compute,'gapCandidateCount':gaps,'markerCandidateCount':marks,'truncated':truncated,'distinctRgb':d not in seen});seen.add(d)
   ended=ns()
  finally:await s.close()
  w=(ended-start)/1e9;c1=proc.cpu_times()
  obj={'variant':variant,'actualSourceOriginalPinnedArena':True,'actualDurationSec':w,'actualConsumedFrames':len(rows),'actualDistinctDecodedRGB':len(seen),'actualDistinctRGBHz':len(seen)/w,'sourceEvents':s.seq,'actualAck':s.acks,'overflow':s.overflow,'ackErrors':s.ackErrors,'blockedOutside':len(blocked),'pageErrors':errors,'actualReceiptToDigestP50Ms':float(np.percentile([r['actualReceiptToDigestMs'] for r in rows],50)),'actualReceiptToDigestP95Ms':float(np.percentile([r['actualReceiptToDigestMs'] for r in rows],95)),'actualComputeP95Ms':float(np.percentile([r['computeMs'] for r in rows],95)),'actualProcessCpuSeconds':(c1.user+c1.system)-(c0.user+c0.system),'actualObservedProcessPeakRssMiB':peak/1048576,'actualModelRequests':0,'actualGameplayInputs':0,'allConsumed':rows}
  write(out,obj);print({k:v for k,v in obj.items() if k!='allConsumed'})
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--variant',choices=('v1','v2'),default='v1');p.add_argument('--output',type=Path,required=True);a=p.parse_args();asyncio.run(main(a.variant,a.output))
