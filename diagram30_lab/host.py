"""Verified third-party editor on an isolated local static server. No DOM/JS app state."""
import contextlib,http.server,functools,threading,time,hashlib,io
from urllib.parse import urlsplit,quote
from pathlib import Path
from PIL import Image
import numpy as np
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];APP=ROOT/'.tools/diagram30/webapp';WAR=ROOT/'.tools/diagram30/drawio-v32.3.0.war'
PIN='f554a8d8c897b626779e96959b7a2a617c1ead9817a50e78e0facaca3fdcc044';W,H=1536,1000
class Handler(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
 def list_directory(self,path):self.send_error(403);return None
class BoardHost:
 def __init__(self):
  assert WAR.stat().st_size==48556259 and hashlib.sha256(WAR.read_bytes()).hexdigest()==PIN and (APP/'index.html').is_file()
  self.server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(APP)));self.port=self.server.server_address[1];self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start();self.p=sync_playwright().start();self.b=self.p.chromium.launch(channel='msedge',headless=True,args=['--mute-audio','--disable-gpu','--disable-background-networking','--disable-extensions','--disable-sync','--no-first-run','--disable-blink-features=FileSystemAccessLocal']);self.ctx=None;self.page=None;self.blocked=0
 def launch(self,starter=None):
  if self.ctx:self.ctx.close()
  self.ctx=self.b.new_context(viewport={'width':W,'height':H},device_scale_factor=1,color_scheme='light',service_workers='block',accept_downloads=True);self.blocked=0
  def route(r):
   p=urlsplit(r.request.url)
   if p.scheme=='http' and p.hostname=='127.0.0.1' and p.port==self.port:r.continue_()
   else:self.blocked+=1;r.abort()
  self.ctx.route('**/*',route);self.page=self.ctx.new_page();url=f'http://127.0.0.1:{self.port}/?offline=1&local=1&lockdown=1&pwa=0&mode=device&gapi=0&od=0&gh=0&gl=0&db=0&tr=0&lang=en'
  # Official raw-location hash is fixture setup only, never exposed to planner.
  if starter is not None:url+='#R'+quote(Path(starter).read_text('utf8'),safe='')
  self.page.goto(url,wait_until='load',timeout=25000);self.page.wait_for_timeout(900)
 def frame(self):return np.asarray(Image.open(io.BytesIO(self.page.screenshot(type='png'))).convert('RGB'))
 def capture(self,p):
  p=Path(p);p.parent.mkdir(exist_ok=True,parents=True);self.page.screenshot(path=str(p));return hashlib.sha256(p.read_bytes()).hexdigest()
 def click(self,x,y):self.page.mouse.click(float(x),float(y))
 def key(self,key):self.page.keyboard.press(key)
 def wait(self,ms):self.page.wait_for_timeout(ms)
 def save_native(self,output,observer):
  # Routine post-task artifact collection, not a model/edit action. Visible Save As dialog only.
  output=Path(output);assert not output.exists();self.key('Control+s');self.wait(380);rgb=self.frame()
  q=observer.label(rgb,[906,534,978,565]);tag=observer.label(rgb,[545,417,612,448]);assert q['label'].casefold() in ('save','ok') and q['confidence']>=.68 and 'save' in tag['label'].casefold(),'Visible native Save confirmation unavailable'
  self.click(795,432);self.key('Control+a');self.page.keyboard.type('diagram-output.drawio')
  with self.page.expect_download(timeout=6000) as e:self.click(941,550)
  e.value.save_as(output);assert output.exists() and output.stat().st_size>200;return {'saved':True,'bytes':output.stat().st_size,'sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'ordinaryUiSave':True}
 def close(self):
  try:
   if self.ctx:self.ctx.close()
   self.b.close();self.p.stop()
  finally:self.server.shutdown();self.server.server_close();self.thread.join(4)
