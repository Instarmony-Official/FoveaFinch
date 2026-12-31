"""Isolated actual native draw.io developer session with compositor RGB only."""
import asyncio,base64,contextlib,functools,hashlib,http.server,io,json,threading,time
from pathlib import Path
from urllib.parse import quote,urlsplit
from PIL import Image
from playwright.async_api import async_playwright
from diagram30_lab.host import APP,WAR,PIN,Handler
ROOT=Path(__file__).resolve().parents[1];W,H=1536,1000
def ns():return time.perf_counter_ns()
def sha(b):return hashlib.sha256(b).hexdigest()
STARTER=ROOT/'docs/diagram31/development/direct_coordinates/final.drawio'
@contextlib.asynccontextmanager
async def draw_session():
 assert WAR.stat().st_size==48556259 and sha(WAR.read_bytes())==PIN and STARTER.is_file()
 s=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(APP)));t=threading.Thread(target=s.serve_forever,daemon=True);t.start();origin=f'http://127.0.0.1:{s.server_port}'
 try:
  async with async_playwright() as p:
   b=await p.chromium.launch(channel='msedge',headless=True,args=['--mute-audio','--disable-background-networking','--disable-extensions','--disable-sync','--disable-component-update','--disable-blink-features=FileSystemAccessLocal'])
   try:
    c=await b.new_context(viewport={'width':W,'height':H},device_scale_factor=1,color_scheme='light',service_workers='block');page=await c.new_page();blocked=[];errors=[]
    async def route(r):
     if r.request.url.startswith(origin+'/'):await r.continue_()
     else:blocked.append(r.request.url.split(':')[0]);await r.abort()
    await c.route('**/*',route);page.on('pageerror',lambda e:errors.append(type(e).__name__))
    url=origin+'/?offline=1&local=1&lockdown=1&pwa=0&mode=device&gapi=0&od=0&gh=0&gl=0&db=0&tr=0&lang=en#R'+quote(STARTER.read_text('utf8'),safe='')
    await page.goto(url,wait_until='load',timeout=25000);await asyncio.sleep(.9)
    yield c,page,blocked,errors
   finally:await b.close()
 finally:s.shutdown();s.server_close();t.join(4)
class DrawStream:
 def __init__(self,c,p):self.c=c;self.p=p;self.latest=None;self.seq=0;self.q=asyncio.Queue(maxsize=30);self.ack=0;self.overflow=0;self.errors=0;self.running=False
 def recv(self,msg):
  if not self.running:return
  self.seq+=1;t=ns()
  try:self.q.put_nowait(msg['sessionId'])
  except asyncio.QueueFull:self.overflow+=1;return
  self.latest={'seq':self.seq,'receiptNs':t,'sourceTimestamp':(msg.get('metadata') or {}).get('timestamp'),'raw':base64.b64decode(msg['data'])}
 async def worker(self):
  while True:
   x=await self.q.get()
   if x is None:self.q.task_done();return
   try:await self.cdp.send('Page.screencastFrameAck',{'sessionId':x});self.ack+=1
   except Exception:self.errors+=1
   finally:self.q.task_done()
 async def start(self):
  self.cdp=await self.c.new_cdp_session(self.p);self.running=True;self.cdp.on('Page.screencastFrame',self.recv);self.thread=asyncio.create_task(self.worker());await self.cdp.send('Page.startScreencast',{'format':'jpeg','quality':78,'maxWidth':W,'maxHeight':H,'everyNthFrame':1})
 async def next(self,after,timeout=.12):
  stop=ns()+int(timeout*1e9)
  while not self.latest or self.latest['seq']<=after:
   if ns()>=stop:return None
   await asyncio.sleep(.002)
  return dict(self.latest)
 async def close(self):
  self.running=False;await self.cdp.send('Page.stopScreencast');await asyncio.wait_for(self.q.join(),timeout=3);await self.q.put(None);await self.thread;self.cdp.remove_listener('Page.screencastFrame',self.recv);await self.cdp.detach()
def decode(f):
 im=Image.open(io.BytesIO(f['raw'])).convert('RGB')
 assert im.size==(W,H)
 return im
async def prep():
 out=ROOT/'proof/text35-selective';out.mkdir(parents=True,exist_ok=True)
 async with draw_session() as (c,p,b,e):
  raw=await p.screenshot(type='png');(out/'setup.png').write_bytes(raw);print('actual visible setup screen',sha(raw),flush=True)
if __name__=='__main__':asyncio.run(prep())
