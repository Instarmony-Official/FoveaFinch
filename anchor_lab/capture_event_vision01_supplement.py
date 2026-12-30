"""Independent native RGB compositor event corpus, exact source packets only."""
import asyncio,base64,hashlib,json,datetime,time,io
from pathlib import Path
from PIL import Image
from playwright.async_api import async_playwright
import capture06 as base
from capture06 import Collector,navigate,save_rule,sha,rel,write,utc,now
base.MAX_EVENTS=230
ROOT=Path(__file__).resolve().parents[1];DOC=ROOT/'docs/anchor';RAW=ROOT/'proof/anchor-lab/event-vision01-supplement';PUB=DOC/'event-vision01-supplement'
PRE=DOC/'event-vision01-supplement-preregistration.json';MAN=DOC/'event-vision01-supplement-manifest.json';IDX=DOC/'event-vision01-supplement-inputs.json'
PIN='b28e234afad0af3cfa3f3978d3d383774bb718601249098ae0b810bca048a8a0'
RULE={
'mole-patrol':'Click a mole as soon as it pops up. Hit 15 to pass. A click on nothing costs 1. Moles in red hats are friends, and hitting one costs 3.',
'fruit-slicer':'Hold the mouse button and swipe through the flying fruit. Keep each swipe short. Slice 20 to pass. Touching a black bomb costs 3, and a fruit that falls costs 1.',
'table-tennis':'You are the blue bat on the right and you follow the mouse up and down. The edge of the bat gives a sharper angle. First to 5 wins. If the computer gets there first, the score goes back to 0.',
'sky-hopper':'The ball bounces by itself. Hold left or right to drift and let go to stop. Bounce up from platform to platform to the top golden platform.'}
def save_frames(c,collector,s,d,q):
 first=None;seen=set();prior_rgb=None;last_ts=-1;acks={x['eventSequence']:x for x in c['stream']['ackRows']}
 for i,e in enumerate(collector.events):
  raw=base64.b64decode(e['data'],validate=True);src=d/f'{i:03}.jpg';pub=q/f'{i:03}.jpg'
  with Image.open(io.BytesIO(raw)) as im:assert im.size==(960,675) and im.format=='JPEG' and im.mode=='RGB';rgb=sha(im.tobytes())
  src.write_bytes(raw);pub.write_bytes(raw)
  t=e['receiptMonotonicNs'];first=t if first is None else first;ms=(t-first)/1e6;ts=e['sourceTimestampSeconds'];fresh=isinstance(ts,(int,float)) and ts>last_ts
  if fresh:last_ts=ts
  rev=s['revokeAtMs'] is not None and ms>=s['revokeAtMs']
  c['frames'].append(dict(index=i,path=rel(pub),sha256=sha(raw),bytes=len(raw),sourcePath=rel(src),sourceSha256=sha(raw),sourceBytes=len(raw),rgbSha256=rgb,receiptMonotonicNs=t,observationMonotonicNs=t,relativeMs=ms,sourceTimestampSeconds=ts,eventSequence=e['eventSequence'],sourceFresh=fresh,distinctRGB=rgb not in seen,differentFromPriorRGB=rgb!=prior_rgb,ack=acks[e['eventSequence']],goalVersion=2 if rev else 1,goalAuthorized=not rev))
  seen.add(rgb);prior_rgb=rgb
 c['uniqueRgbFrames']=len(seen);last=-1
 for j,off in enumerate(s['checkpointOffsetsMs']):
  f=next((f for f in c['frames'] if f['sourceFresh'] and f['index']>last and off<=f['relativeMs']<=off+75),None)
  c['checkpoints'].append(dict(checkpointIndex=j,offsetMs=off,frameIndex=f['index'] if f else None,relativeMs=f['relativeMs'] if f else None))
  if f:last=f['index']
async def main():
 assert sha(PRE.read_bytes())==PIN
 assert not any(x.exists() for x in [RAW,PUB,MAN,IDX]);RAW.mkdir(parents=True);PUB.mkdir(parents=True)
 p=json.loads(PRE.read_text());m=dict(schema='foveafinch-event-vision01-supplement-manifest-v1',preregistrationSha256=PIN,createdUtc=utc(),nativeViewportSize=[1280,900],representationSize=[960,675],contexts=[])
 rows=[]
 async with async_playwright() as pl:
  browser=await pl.chromium.launch(channel='msedge',headless=True,args=['--mute-audio','--disable-background-networking'])
  try:
   for s in p['slots']:
    ident=s['id'];q=PUB/ident;d=RAW/ident;q.mkdir();d.mkdir();ctx=None
    c=dict(id=ident,title=s['title'],split=s['split'],leaseMode=s['leaseMode'],visualScope=s['visualScope'],visibleRule=RULE[s['title']],revokeAtMs=s['revokeAtMs'],plannedSlot=s,status='capturing',rule=None,frames=[],checkpoints=[])
    m['contexts'].append(c);write(MAN,m)
    try:
     ctx,page=await navigate(browser,s);await page.wait_for_timeout(120)
     start=now();raw=await page.screenshot(type='png');end=now();c['rule']=save_rule(raw,q,d,start,end)
     await asyncio.sleep(max(0,s['delayAfterRuleMs']/1000-(now()-end)/1e9))
     cdp=await ctx.new_cdp_session(page);collector=Collector(cdp,s['durationMs']);c['stream']=await collector.collect();await cdp.detach();await ctx.close();ctx=None
     save_frames(c,collector,s,d,q);c['status']='captured' if c['frames'] else 'failed_no_events'
    except Exception as e:
     c['status']='capture_or_storage_failure';c['errorType']=type(e).__name__
    finally:
     if ctx:await ctx.close()
     while len(c['checkpoints'])<len(s['checkpointOffsetsMs']):
      j=len(c['checkpoints']);c['checkpoints'].append(dict(checkpointIndex=j,offsetMs=s['checkpointOffsetsMs'][j],frameIndex=None,relativeMs=None))
     by={f['index']:f for f in c['frames']}
     for cp in c['checkpoints']:
      f=by.get(cp['frameIndex'])
      prevs=[g for g in c['frames'] if f and g['sourceFresh'] and g['index']<f['index'] and 65 <= f['relativeMs']-g['relativeMs'] <= 100]
      prior=min(prevs,key=lambda g:(abs(f['relativeMs']-g['relativeMs']-82.5),g['index'])) if prevs else None
      delta=f['relativeMs']-prior['relativeMs'] if f and prior else None
      rows.append(dict(id=f'{ident}-cp{cp["checkpointIndex"]:02}',contextId=ident,title=s['title'],split=s['split'],visualScope=s['visualScope'],leaseMode=s['leaseMode'],visibleRule=c['visibleRule'],rule=c['rule'],checkpoint=cp,current=f,previous=prior,actualPairDeltaMs=delta,status='paired' if f and prior else ('missing_prior' if f else 'missing_current')))
     write(MAN,m)
    print(ident,c['status'],len(c['frames']),sum(cp['frameIndex'] is not None for cp in c['checkpoints']),c.get('stream',{}).get('overflowEventCount'),flush=True)
  finally:await browser.close()
 write(IDX,dict(schema='foveafinch-event-vision01-supplement-inputs-v1',manifestSha256=sha(MAN.read_bytes()),representationSize=[960,675],modelInputBoundary='Actual RGB only, visible rule, scope, external authorization; all manual labels/event identities separate.',frames=rows))
 print('manifest',sha(MAN.read_bytes()),'inputs',sha(IDX.read_bytes()),'rows',len(rows),flush=True)
if __name__=='__main__':asyncio.run(main())
