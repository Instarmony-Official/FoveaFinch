"""Developer preflight only: exact official visible navigation, no game actions."""
import asyncio,json,datetime,statistics
from .host import ROOT,browser_session,shot,Stream,ns,rgb,sha,write
from .prep34 import CARDS
PROMPTS={'A1':(704,693),'A2':(704,705),'C2':(704,705)}
COPY={'A1':(624,633),'A2':(624,642),'C2':(624,642)}
START={'A1':(640,590),'A2':(640,604),'C2':(640,604)}
async def prepare(page,k,out=None):
 await page.mouse.click(*CARDS[k]);await asyncio.sleep(.25)
 await page.mouse.click(*PROMPTS[k]);await asyncio.sleep(.18)
 # The native black-box button selects Agent mode. No clipboard read.
 await page.mouse.click(*COPY[k]);await asyncio.sleep(.25)
 if out:await shot(page,out/(k+'-agent-prep.png'))
async def preflight(k,duration=10):
 out=ROOT/'proof/arena34-admission'
 async with browser_session() as (ctx,page,blocked,errors):
  await prepare(page,k,out)
  s=Stream(ctx,page);await s.start()
  try:
   await page.mouse.click(*START[k]);start=ns();after=-1;rows=[];seen=set();saved=-1
   while ns()<start+duration*1e9:
    f=await s.next(after,.1)
    if f is None:continue
    after=f['seq'];t=ns();im=rgb(f);d=sha(im.tobytes());elapsed=(f['receiptNs']-start)/1e6
    if elapsed<0:continue
    r={'seq':after,'sourceTimestamp':f['sourceTimestamp'],'receiptNs':f['receiptNs'],'elapsedMs':elapsed,'jpegSha256':f['jpegSHA'],'rgbSha256':d,'decodeHashMs':(ns()-t)/1e6,'newRgb':d not in seen};rows.append(r);seen.add(d)
    bucket=int(elapsed//1500)
    if saved<bucket:
     saved=bucket;im.save(out/(k+'-dev-'+str(bucket)+'.png'))
   end=ns()
  finally:await s.close()
  gaps=[(b['receiptNs']-a['receiptNs'])/1e6 for a,b in zip(rows,rows[1:])]
  result={'task':k,'actualOriginalBrowser':True,'agentNavigationViaVisibleControls':True,'actualInputToGame':0,'startButtonClickedOnce':True,'durationSec':(end-start)/1e9,'startNs':start,'endNs':end,'sourceEvents':s.seq,'actualConsumed':len(rows),'uniqueRgb':len(seen),'actualDistinctRgbHz':len(seen)/((end-start)/1e9),'actualConsumedHz':len(rows)/((end-start)/1e9),'actualAckCount':s.acks,'overflow':s.overflow,'ackErrors':s.ackErrors,'medianReceiptGapMs':statistics.median(gaps) if gaps else None,'blockedOutsideRequests':len(blocked),'pageErrors':errors,'allConsumed':rows}
  write(out/(k+'-stream.json'),result);print({key:v for key,v in result.items() if key!='allConsumed'},flush=True)
async def main():
 for k in ('A1','A2'):await preflight(k)
if __name__=='__main__':asyncio.run(main())
