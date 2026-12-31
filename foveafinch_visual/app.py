"""Owned local native app host profiles; policy sees RGB and ordinary input only.

App profile supplies verified normal startup, bounded primitive transport and
ordinary native Save. No app DOM, hidden canvas/graph or source inspection by
controller. User file is explicitly supplied, copied for raster editing.
"""
import hashlib,shutil,uuid,time
from pathlib import Path
from urllib.parse import urlsplit
from PIL import Image
import numpy as np
from diagram30_lab.host import BoardHost,ROOT,WAR,APP
from diagram30_lab.vision import Observer as CropOCR
from editor_lab.host import Editor,VIEW
from editor_lab.pixels import Anchors as PaintChrome
from foveafinch_sdk.contracts import require
def save_paint_native(e):
    # The exact original visible native Save As macro from the earlier JS Paint
    # recorder, now free of the old experimental observer imports.
    a=PaintChrome();a.assert_anchor(e.frame(),'classic-file',.86);e.key('Control+Shift+s');a.assert_anchor(e.frame(),'save-title',.90)
    a.assert_anchor(e.frame(),'save-png',.90);e.click(480,375);e.key('Control+a');e.text('foveafinch-output')
    f=e.capture('save-dialog');a.assert_anchor(f,'save-png',.90);a.assert_anchor(f,'save-button',.90);e.click(695,377)
    return e.finish_download()

class OwnedPaintEditor(Editor):
    def allow(self):
        if self.stopped or self.page.is_closed() or not self.page.url.startswith(self.host.origin+'/') or len(self.ctx.pages)!=1:raise RuntimeError('Input outside owned isolated native editor')
        if len(self.trace)>=350 or time.perf_counter()-self.started>900:raise RuntimeError('Owned local editor session budget exceeded')
class App:
    draw_caps=('rename','bold','drag','click','hold')
    paint_caps=('mark','click','hold')
    def __init__(self,name,starter,out):
        self.name=name;self.starter=Path(starter);self.out=Path(out);self.exported=False;self._closed=False
        require(self.starter.is_file() and self.starter.stat().st_size<=20*1024*1024,'Explicit existing local starter file <=20MiB required')
        self.sha=hashlib.sha256(self.starter.read_bytes()).hexdigest()
        if name=='drawio':
            require(self.starter.suffix.lower()=='.drawio' and WAR.is_file() and (APP/'index.html').is_file(),'Native draw.io starter and pinned local app required')
            self.h=BoardHost();self.capabilities=list(self.draw_caps)
            try:self.h.launch(self.starter)
            except Exception:self.h.close();raise
            self.ocr=CropOCR()
        elif name=='jspaint':
            require(self.starter.suffix.lower()=='.png','Explicit local PNG starter required')
            with Image.open(self.starter) as z:
                require(z.format=='PNG' and 1<=z.width<=2048 and 1<=z.height<=2048,'Bounded PNG required')
            sandbox=ROOT/'proof/editor-calibration'/('visual39-'+uuid.uuid4().hex+'.png');sandbox.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(self.starter,sandbox)
            self.h=OwnedPaintEditor(sandbox,self.out/'native-paint');self.capabilities=list(self.paint_caps);self.h.__enter__();self.ocr=None
            self.paint_chrome=PaintChrome()
        else:raise ValueError('Unsupported isolated native app profile')
    def owned(self):
        try:
            h=self.h
            if self._closed or h.ctx is None or h.page is None or h.page.is_closed() or len(h.ctx.pages)!=1 or h.ctx.pages[0]!=h.page:return False
            u=urlsplit(h.page.url)
            if self.name=='drawio':return u.scheme=='http' and u.hostname=='127.0.0.1' and u.port==h.port
            return u.scheme=='http' and u.hostname=='127.0.0.1' and h.page.url.startswith(h.host.origin+'/') and not h.stopped
        except Exception:return False
    def check(self):require(self.owned(),'Owned local browser context or focus unavailable')
    def frame(self):self.check();return self.h.frame()
    def click(self,x,y):self.check();self.h.page.mouse.click(float(x),float(y));self.wait(80)
    def double_click(self,x,y):self.check();self.h.page.mouse.dblclick(float(x),float(y));self.wait(140)
    def key(self,key):
        self.check();require(key in ('Control+a','Control+Enter','Control+b','Escape','Control+z'),'Unsupported ordinary native key');self.h.page.keyboard.press(key);self.wait(85)
    def text(self,text):self.check();self.h.page.keyboard.type(text);self.wait(70)
    def drag(self,a,b):
        self.check();m=self.h.page.mouse;m.move(*a);m.down()
        try:m.move(*b,steps=16)
        finally:m.up()
        self.wait(140)
    def wait(self,ms):self.h.page.wait_for_timeout(ms)
    def visible_label(self,im,box):require(self.ocr is not None,'Cropped label verification unavailable');return self.ocr.label(im,box)
    def blocked(self):return self.h.blocked
    def save(self):
        self.check();require(not self.exported,'One native export per session; create a fresh session to export again')
        if self.name=='drawio':
            p=self.out/'actual-output.drawio';self.h.save_native(p,self.ocr)
        else:
            p=save_paint_native(self.h);require(p is not None,'Native Save dialog did not create a verified download')
            dst=self.out/'actual-output.png';require(not dst.exists(),'Output already exists');shutil.copyfile(p,dst);p=dst
        self.exported=True;return p
    def close(self):
        if self._closed:return
        self._closed=True
        if self.name=='drawio':self.h.close()
        else:self.h.__exit__()
