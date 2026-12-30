"""Prospective native RGB capture with fixed context and paired-frame schedules."""
import asyncio,base64,hashlib,json,datetime,time,io
from pathlib import Path
from PIL import Image
from playwright.async_api import async_playwright
from capture06 import Collector,navigate,save_rule,sha,rel,write,utc,now
ROOT=Path(__file__).resolve().parents[1];DOC=ROOT/'docs/anchor';RAW=ROOT/'proof/anchor-lab/vision-feature01';PUB=DOC/'vision-feature01'
PRE=DOC/'vision-feature01-preregistration.json';MAN=DOC/'vision-feature01-manifest.json';IDX=DOC/'vision-feature01-inputs.json'
PIN='5f46e854b46a7aeb44288f43dfbaac83534a699eacf89776e1695b316fb6219c'
def payload(e,d,q,index,first,acks):
 raw=base64.b64decode(e['data'],validate=True);src=d/f'event-{index:03}.jpg';out=q/f'event-{index:03}.jpg'
 assert not src.exists() and not out.exists()
 with Image.open(io.BytesIO(raw)) as im:
  assert im.format=='JPEG' and im.size==(960,675) and im.mode=='RGB'
  rgb=sha(im.tobytes())
 src.write_bytes(raw);out.write_bytes(raw)
 return dict(index=index,path=rel(out),sha256=sha(raw),bytes=len(raw),sourcePath=rel(src),sourceSha256=sha(raw),sourceBytes=len(raw),rgbSha256=rgb,receiptMonotonicNs=e['receiptMonotonicNs'],relativeMs=(e['receiptMonotonicNs']-first)/1e6,sourceTimestampSeconds=e['sourceTimestampSeconds'],eventSequence=e['eventSequence'],ack=acks[e['eventSequence']])
async def main():
 assert sha(PRE.read_bytes())==PIN
 assert not RAW.exists() and not PUB.exists() and not MAN.exists() and not IDX.exists()
 RAW.mkdir(parents=True);PUB.mkdir(parents=True)
 p=json.loads(PRE.read_text());m=dict(schema='foveafinch-vision-feature01-manifest-v1',preregistrationSha256=PIN,createdUtc=utc(),nativeViewport=[1280,900],representationSize=[960,675],contexts=[])
 rows=[]
 async with async_playwright() as pl:
  browser=await pl.chromium.launch(channel='msedge',headless=True,args=['--mute-audio','--disable-background-networking'])
  try:
   for s in p['slots']:
    ident=s['id'];q=PUB/ident;d=RAW/ident;q.mkdir();d.mkdir();ctx=None
    c=dict(id=ident,title=s['title'],split=s['split'],plannedSlot=s,status='capture_started',rule=None,frames=[],pairs=[])
    m['contexts'].append(c);write(MAN,m)
    try:
     ctx,page=await navigate(browser,s);await page.wait_for_timeout(120)
     t0=now();raw=await page.screenshot(type='png');t1=now();c['rule']=save_rule(raw,q,d,t0,t1)
     await asyncio.sleep(max(0,s['delayAfterRuleMs']/1000-(now()-t1)/1e9))
     cdp=await ctx.new_cdp_session(page);collector=Collector(cdp,s['durationMs']);c['stream']=await collector.collect();await cdp.detach();await ctx.close();ctx=None
     events=collector.events;first=events[0]['receiptMonotonicNs'] if events else None
     good=[];last_ts=-1
     for i,e in enumerate(events):
      ts=e['sourceTimestampSeconds']
      if isinstance(ts,(int,float)) and ts>last_ts:
       good.append((i,e,(e['receiptMonotonicNs']-first)/1e6));last_ts=ts
     c['receivedEvents']=[dict(index=i,eventSequence=e['eventSequence'],receiptMonotonicNs=e['receiptMonotonicNs'],sourceTimestampSeconds=e['sourceTimestampSeconds']) for i,e in enumerate(events)]
     acks={x['eventSequence']:x for x in c['stream']['ackRows']};saved={}
     for j,target in enumerate(s['currentOffsetsMs']):
      current=next((v for v in good if target<=v[2]<=target+100),None)
      prev=None
      if current:
       eligible=[v for v in good if v[0]<current[0] and 80<=current[2]-v[2]<=120]
       if eligible:prev=min(eligible,key=lambda v:(abs(current[2]-v[2]-100),v[0]))
      for v in [current,prev]:
       if v and v[0] not in saved:saved[v[0]]=payload(v[1],d,q,v[0],first,acks)
      row=dict(id=f'{ident}-sample{j+1:02}',contextId=ident,title=s['title'],split=s['split'],visualScope=s['visualScope'],plannedOffsetMs=target,rule=c['rule'],current=saved.get(current[0]) if current else None,previous=saved.get(prev[0]) if prev else None,actualPairDeltaMs=current[2]-prev[2] if current and prev else None,status='paired' if current and prev else 'missing_previous' if current else 'missing_current')
      c['pairs'].append(row);rows.append(row)
     c['frames']=list(saved.values());c['status']='captured' if events else 'failed_no_events'
    except Exception as e:
     c['status']='capture_or_storage_failure';c['errorType']=type(e).__name__
     present={r['id'] for r in c['pairs']}
     for j,target in enumerate(s['currentOffsetsMs']):
      ident2=f'{ident}-sample{j+1:02}'
      if ident2 not in present:
       row=dict(id=ident2,contextId=ident,title=s['title'],split=s['split'],visualScope=s['visualScope'],plannedOffsetMs=target,rule=c['rule'],current=None,previous=None,actualPairDeltaMs=None,status='capture_failure')
       c['pairs'].append(row);rows.append(row)
    finally:
     if ctx:await ctx.close()
     write(MAN,m)
    print(ident,c['status'],[(x['status'],round(x['actualPairDeltaMs'],2) if x['actualPairDeltaMs'] else None) for x in c['pairs']],flush=True)
  finally:await browser.close()
 # Only selected rule and pairs, no labels.
 write(IDX,dict(schema='foveafinch-vision-feature01-inputs-v1',manifestSha256=sha(MAN.read_bytes()),representationSize=[960,675],modelInputBoundary='Only current/previous RGB and visible rule and visual class scope; path/id/metadata are binding, not model features.',frames=rows))
 print('source',sha(MAN.read_bytes()),'inputs',sha(IDX.read_bytes()),'rows',len(rows),flush=True)
if __name__=='__main__':asyncio.run(main())
