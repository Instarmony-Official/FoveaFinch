"""Real native compositor stream; no DOM, Runtime, hidden state, or game input.
Only isolated normal practice navigation, actual screencast frames + ACK.
All received in-window events retained. Checkpoint indices derived from receipt
clock by fixed first-fresh-source-event-at/after schedule, never future visual labels.
"""
import asyncio,base64,hashlib,json,datetime,time,io
from pathlib import Path
from PIL import Image
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'proof/anchor-lab/corpus06';PUB=ROOT/'docs/anchor/corpus06';DOC=PUB.parent
PRE=DOC/'corpus06-preregistration.json';MAN=DOC/'corpus06-manifest.json';IDX=DOC/'corpus06-inputs.json'
UI=ROOT/'.tools/skydive-v2/index.html'
PRE_SHA='879ecd7943de86d6244e470804caa2420479a1ab582f82b36ac1693a7178868f'
WIDTH,HEIGHT=960,675
MAX_EVENTS=320

def sha(raw):return hashlib.sha256(raw).hexdigest()
def rel(p):return p.relative_to(ROOT).as_posix()
def write(p,o):p.write_bytes((json.dumps(o,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def now():return time.perf_counter_ns()

async def navigate(browser,slot):
    c=await browser.new_context(viewport={'width':1280,'height':900},device_scale_factor=1,service_workers='block')
    async def route(r):
        if r.request.url.startswith(UI.parent.as_uri()+'/'):await r.continue_()
        else:await r.abort()
    await c.route('**/*',route)
    page=await c.new_page();await page.goto(UI.as_uri(),wait_until='load')
    await page.wait_for_timeout(500);await page.mouse.wheel(0,2100);await page.wait_for_timeout(500)
    for _ in range(slot['screen']-1):await page.mouse.wheel(0,690);await page.wait_for_timeout(450)
    await page.mouse.click(*slot['launchXY']);return c,page

class Collector:
    def __init__(self,cdp,duration_ms):
        self.cdp=cdp;self.duration_ns=int(duration_ms*1e6);self.start_ns=None;self.end_ns=None
        self.events=[];self.ackq=asyncio.Queue();self.ack_rows=[];self.total_events=0;self.overflow=0;self.outside=0
        self.active=False;self.task=None;self.error=None
    def on_event(self,msg):
        receipt=now();self.total_events+=1;seq=self.total_events;ident=msg.get('sessionId')
        self.ackq.put_nowait((seq,ident,receipt))
        if not self.active or not self.start_ns or receipt>self.start_ns+self.duration_ns:
            self.outside+=1;return
        if len(self.events)>=MAX_EVENTS:
            self.overflow+=1;return
        met=msg.get('metadata') or {}
        self.events.append({'eventSequence':seq,'sessionId':ident,'data':msg['data'],'receiptMonotonicNs':receipt,
                            'sourceTimestampSeconds':met.get('timestamp')})
    async def ack_worker(self):
        while True:
            row=await self.ackq.get()
            if row is None:self.ackq.task_done();break
            seq,ident,receipt=row;start=now();ok=True;err=None
            try:await self.cdp.send('Page.screencastFrameAck',{'sessionId':ident})
            except Exception as e:ok=False;err=type(e).__name__
            self.ack_rows.append({'eventSequence':seq,'receiptMonotonicNs':receipt,'ackStartMonotonicNs':start,'ackEndMonotonicNs':now(),'ok':ok,'errorType':err})
            self.ackq.task_done()
    async def collect(self):
        self.cdp.on('Page.screencastFrame',self.on_event);self.task=asyncio.create_task(self.ack_worker());self.active=True;self.start_ns=now()
        try:
            await self.cdp.send('Page.startScreencast',{'format':'jpeg','quality':66,'maxWidth':WIDTH,'maxHeight':HEIGHT,'everyNthFrame':1})
            elapsed=(now()-self.start_ns)/1e9;await asyncio.sleep(max(0,self.duration_ns/1e9-elapsed))
        except Exception as e:self.error=type(e).__name__
        finally:
            self.active=False;self.end_ns=now()
            try:await self.cdp.send('Page.stopScreencast')
            except Exception as e:self.error=self.error or type(e).__name__
            await asyncio.sleep(.03)
            try:await asyncio.wait_for(self.ackq.join(),timeout=4.)
            except asyncio.TimeoutError:self.error=self.error or 'ack_drain_timeout'
            self.cdp.remove_listener('Page.screencastFrame',self.on_event)
            self.ackq.put_nowait(None)
            try:await asyncio.wait_for(self.task,timeout=2.)
            except asyncio.TimeoutError:self.error=self.error or 'ack_worker_timeout'
        return {'startMonotonicNs':self.start_ns,'endMonotonicNs':self.end_ns,'plannedDurationMs':self.duration_ns/1e6,
                'receivedEventCountAll':self.total_events,'outsideWindowEventCount':self.outside,'overflowEventCount':self.overflow,
                'errorType':self.error,'ackRows':self.ack_rows}

def save_rule(raw,q,d,begin,end):
    src=d/'rule.png';src.write_bytes(raw);p=q/'rule.jpg'
    with Image.open(io.BytesIO(raw)) as im:im.convert('RGB').resize((WIDTH,HEIGHT),Image.Resampling.LANCZOS).save(p,quality=90,format='JPEG')
    return {'path':rel(p),'sha256':sha(p.read_bytes()),'sourcePath':rel(src),'sourceSha256':sha(raw),'captureStartMonotonicNs':begin,'captureEndMonotonicNs':end}

def save_frames(clip,collector,slot,d,q):
    first=None;seen_rgb=set();last_rgb=None;acks={x['eventSequence']:x for x in clip['stream']['ackRows']};frames=[]
    for j,m in enumerate(collector.events):
        raw=base64.b64decode(m['data'],validate=True);src=d/f'{j:03}.jpg';src.write_bytes(raw)
        with Image.open(io.BytesIO(raw)) as im:
            if im.format!='JPEG':raise ValueError('Unexpected stream encoding')
            rgb=im.convert('RGB');size=list(rgb.size);native_digest=sha(rgb.tobytes())
            if rgb.size!=(WIDTH,HEIGHT):
                rgb=rgb.resize((WIDTH,HEIGHT),Image.Resampling.LANCZOS);buf=io.BytesIO();rgb.save(buf,quality=90,format='JPEG');public=buf.getvalue()
            else:public=raw
        # Hash exact pixels the policy sees after reading the public JPEG, not metadata.
        with Image.open(io.BytesIO(public)) as im:rgb_digest=sha(im.convert('RGB').tobytes())
        f=q/f'{j:03}.jpg';f.write_bytes(public)
        t=m['receiptMonotonicNs'];first=t if first is None else first;ms=(t-first)/1e6
        revoked=slot['revokeAtMs'] is not None and ms>=slot['revokeAtMs']
        rec={'index':j,'eventSequence':m['eventSequence'],'sessionId':m['sessionId'],'receiptMonotonicNs':t,'observationMonotonicNs':t,
             'relativeMs':round(ms,6),'sourceTimestampSeconds':m['sourceTimestampSeconds'],'sourceSize':size,
             'path':rel(f),'sha256':sha(public),'sourcePath':rel(src),'sourceSha256':sha(raw),'sourceRgbSha256':native_digest,'rgbSha256':rgb_digest,
             'distinctRGB':rgb_digest not in seen_rgb,'differentFromPriorRGB':rgb_digest!=last_rgb,'ack':acks.get(m['eventSequence']),
             'goalVersion':2 if revoked else 1,'goalAuthorized':not revoked,'source':'actual_cdp_screencast'}
        frames.append(rec);seen_rgb.add(rgb_digest);last_rgb=rgb_digest
    clip['frames']=frames;clip['uniqueRgbFrames']=len(seen_rgb)
    # Checkpoints from real first source-fresh event at/after the fixed receipt-relative
    # offsets. No interpolation; missing offsets are explicitly null.
    clip['checkpoints']=[];prior=-1
    for n,ms in enumerate(range(0,2201,200)):
        r=next((r for r in frames if r['index']>prior and r['relativeMs']>=ms and isinstance(r['sourceTimestampSeconds'],(int,float))),None)
        # The checkpoint is a common current observation; a late next frame
        # after >100ms belongs to a missing checkpoint, not a delayed success.
        if r and r['relativeMs']-ms>100:r=None
        clip['checkpoints'].append({'checkpointIndex':n,'offsetMs':ms,'frameIndex':r['index'] if r else None,'relativeMs':r['relativeMs'] if r else None})
        if r:prior=r['index']
    clip['distinctRgbFpsByPlannedWindow']=round(len(seen_rgb)/(slot['durationMs']/1000.),3)
    clip['distinctRgbFpsByActualReceiptSpan']=round((len(seen_rgb)-1)/max(1e-6,(frames[-1]['receiptMonotonicNs']-frames[0]['receiptMonotonicNs'])/1e9),3) if len(frames)>1 else 0.
    clip['allCheckpointsPresent']=all(x['frameIndex'] is not None for x in clip['checkpoints'])
    clip['allRecordedAcksOk']=all(f['ack'] and f['ack']['ok'] for f in frames)
    return frames

async def main():
    if MAN.exists() or IDX.exists() or RAW.exists() or PUB.exists():raise FileExistsError('No capture overwrites or retakes')
    if sha(PRE.read_bytes())!=PRE_SHA:raise ValueError('Independent preregistration changed')
    slots=json.loads(PRE.read_text('utf8'))['slots'];assert len(slots)>=12 and len({s['title'] for s in slots})>=4
    RAW.mkdir(parents=True);PUB.mkdir(parents=True)
    m={'schema':'anchor.corpus06.stream.v1','createdUtc':utc(),'preregistrationSha256':PRE_SHA,'nativeViewportSize':[1280,900],
       'representationSize':[WIDTH,HEIGHT],'stream':'CDP Page.startScreencast JPEG quality66 everyNthFrame1, actual ACK and receipt sequence; never fallback or interpolation',
       'checkpointSpec':'First actual source-fresh event with real timestamp receipt at/after first receipt+0,200,...2200ms; repeated genuine RGB permitted, distinct content counted separately; max lateness100ms, strictly increasing; null if missing. No cache/interpolation.',
       'clips':[]};all_images=[]
    async with async_playwright() as p:
        browser=await p.chromium.launch(channel='msedge',headless=True,args=['--mute-audio','--disable-background-networking'])
        try:
            for slot in slots:
                ident=slot['id'];d=RAW/ident;q=PUB/ident;d.mkdir();q.mkdir();c=None
                clip={'id':ident,'title':slot['title'],'leaseMode':slot['leaseMode'],'revokeAtMs':slot['revokeAtMs'],
                      'initialGoalVersion':1,'revokedGoalVersion':slot['revokedGoalVersion'],'status':'capturing','rule':None,'frames':[],'checkpoints':[]}
                m['clips'].append(clip);write(MAN,m)
                try:
                    c,page=await navigate(browser,slot);await page.wait_for_timeout(120)
                    t0=now();raw=await page.screenshot(type='png');t1=now();clip['rule']=save_rule(raw,q,d,t0,t1)
                    # Fixed scheduled delay from the actual rule capture end,
                    # including any conversion time, never speed or pause game.
                    await asyncio.sleep(max(0,slot['delayAfterRuleMs']/1000.-(now()-t1)/1e9))
                    cdp=await c.new_cdp_session(page);collector=Collector(cdp,slot['durationMs']);clip['stream']=await collector.collect()
                    await cdp.detach();await c.close();c=None
                    save_frames(clip,collector,slot,d,q);clip['status']='captured' if clip['frames'] else 'failed_no_frames'
                    all_images.extend([clip['rule'],*clip['frames']])
                except Exception as e:
                    clip['status']='capture_or_storage_failure';clip['errorType']=type(e).__name__
                    if clip['rule'] and clip['rule'] not in all_images:all_images.append(clip['rule'])
                finally:
                    if c:await c.close()
                    write(MAN,m);write(IDX,{'schema':'anchor.corpus06.inputs.v1','manifestSha256':sha(MAN.read_bytes()),'images':all_images})
                print(ident,slot['title'],clip['status'],len(clip['frames']),'distinctFPS',clip.get('distinctRgbFpsByPlannedWindow'),'checkpoints',sum(x['frameIndex'] is not None for x in clip['checkpoints']),'acks',clip.get('allRecordedAcksOk'),flush=True)
        finally:await browser.close()
if __name__=='__main__':asyncio.run(main())

