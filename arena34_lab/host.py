"""Original pinned local arena; isolated black-box browser only.
No module reads the benchmark implementation, DOM, state or evaluator answers.
"""
import asyncio,base64,contextlib,functools,hashlib,http.server,io,json,threading,time
from pathlib import Path
from PIL import Image
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1];ARENA=ROOT/'.tools/miniskydive34/skydive-arena'
REV='b7c2c19481b74910b5afabc13981b1d23b92ba17'
W,H=1280,800
def ns():return time.perf_counter_ns()
def sha(b):return hashlib.sha256(b).hexdigest()
def write(p,obj):
 p=Path(p);p.parent.mkdir(exist_ok=True,parents=True);p.write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8')
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*_):pass
class Server:
 def __init__(self):
  if not (ARENA/'index.html').is_file():raise RuntimeError('Pinned arena unavailable')
  self.s=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(ARENA)))
  self.url='http://127.0.0.1:'+str(self.s.server_port)
  self.t=threading.Thread(target=self.s.serve_forever,daemon=True);self.t.start()
 def close(self):self.s.shutdown();self.s.server_close();self.t.join()

@contextlib.asynccontextmanager
async def browser_session(video_dir=None):
 s=Server()
 try:
  async with async_playwright() as p:
   b=await p.chromium.launch(channel='msedge',headless=True,args=['--disable-background-networking','--disable-sync','--disable-component-update','--disable-extensions','--disable-background-timer-throttling','--disable-renderer-backgrounding'])
   try:
    opts={'record_video_dir':str(video_dir),'record_video_size':{'width':W,'height':H}} if video_dir else {}; c=await b.new_context(viewport={'width':W,'height':H},device_scale_factor=1,accept_downloads=True,service_workers='block',locale='en-US',**opts)
    blocked=[];errors=[]
    async def route(r):
     if r.request.url.startswith((s.url+'/', 'data:','blob:')):await r.continue_()
     else:blocked.append(r.request.url.split(':')[0]);await r.abort()
    await c.route('**/*',route)
    page=await c.new_page();page.on('pageerror',lambda e:errors.append(type(e).__name__))
    await page.goto(s.url+'/?lang=en',wait_until='load',timeout=20000);await asyncio.sleep(.3)
    yield c,page,blocked,errors
   finally:
    if 'c' in locals():await c.close()
    await b.close()
 finally:s.close()

class Stream:
 """Native source frames + ACK; strictly distinct source receipt sequence."""
 def __init__(self,c,page):
  self.c=c;self.page=page;self.cdp=None;self.seq=0;self.latest=None;self.pending=asyncio.Queue(maxsize=30);self.active=False;self.rows=[];self.overflow=0;self.acks=0;self.ackErrors=0
 async def start(self):
  self.cdp=await self.c.new_cdp_session(self.page);self.active=True;self.cdp.on('Page.screencastFrame',self.receive);self.worker=asyncio.create_task(self.ack())
  await self.cdp.send('Page.startScreencast',{'format':'jpeg','quality':70,'maxWidth':W,'maxHeight':H,'everyNthFrame':1})
 def receive(self,msg):
  if not self.active:return
  now=ns();self.seq+=1
  try:self.pending.put_nowait(msg['sessionId'])
  except asyncio.QueueFull:self.overflow+=1;return
  raw=base64.b64decode(msg['data']);source=(msg.get('metadata') or {}).get('timestamp')
  self.latest={'seq':self.seq,'receiptNs':now,'sourceTimestamp':source,'raw':raw,'jpegSHA':sha(raw)}
 async def ack(self):
  while True:
   m=await self.pending.get()
   if m is None:self.pending.task_done();return
   try:await self.cdp.send('Page.screencastFrameAck',{'sessionId':m});self.acks+=1
   except Exception:self.ackErrors+=1
   finally:self.pending.task_done()
 async def next(self,after,timeout=.15):
  end=ns()+int(timeout*1e9)
  while not self.latest or self.latest['seq']<=after:
   if ns()>end:return None
   await asyncio.sleep(.002)
  return dict(self.latest)
 async def close(self):
  self.active=False
  try:await self.cdp.send('Page.stopScreencast')
  finally:
   await asyncio.wait_for(self.pending.join(),timeout=3);await self.pending.put(None);await self.worker
   self.cdp.remove_listener('Page.screencastFrame',self.receive);await self.cdp.detach()
def rgb(frame):
 im=Image.open(io.BytesIO(frame['raw'])).convert('RGB')
 if im.size!=(W,H):raise ValueError('Original viewport must be exact; no resize')
 return im
async def shot(page,path):
 b=await page.screenshot(type='png',timeout=7000)
 assert Image.open(io.BytesIO(b)).size==(W,H)
 Path(path).parent.mkdir(exist_ok=True,parents=True);Path(path).write_bytes(b);return sha(b)
async def main():
 out=ROOT/'proof/arena34-admission'
 async with browser_session() as (ctx,page,blocked,errors):
  s=await shot(page,out/'home.png');print('actual screenshot',s,'blocked',len(blocked),'errors',errors,flush=True)
if __name__=='__main__':asyncio.run(main())
