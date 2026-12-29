"""Native compositor screen stream only. No Runtime, DOM, Accessibility or game state."""
import base64
from io import BytesIO
from time import perf_counter
from PIL import Image

class ScreenStream:
    def __init__(self,context,page):
        self.page=page; self.cdp=context.new_cdp_session(page)
        self.seq=0;self.latest=None;self.received=None;self.pending=[];self.active=True
        self.cdp.on("Page.screencastFrame",self._frame)
        self.cdp.send("Page.startScreencast",{"format":"jpeg","quality":66,"maxWidth":1280,"maxHeight":900,"everyNthFrame":1})
    def _frame(self,msg):
        if not self.active:return
        self.seq+=1
        self.latest=msg["data"]
        self.received=perf_counter()
        self.pending.append(msg["sessionId"])
    def _ack(self):
        # Acknowledge outside callbacks to avoid closing-while-acknowledging races.
        pending,self.pending=self.pending,[]
        for ident in pending:
            self.cdp.send("Page.screencastFrameAck",{"sessionId":ident})
    def capture(self,after=-1,timeout=.35):
        start=perf_counter()
        self._ack()
        while (self.latest is None or self.seq<=after) and perf_counter()-start<timeout:
            self.page.wait_for_timeout(6)
            self._ack()
        if self.latest is None or self.seq<=after:
            # Static compositor may not emit; capture a new real image, never reuse old pixels.
            im=Image.open(BytesIO(self.page.screenshot(type="jpeg",quality=66,timeout=5000))).convert("RGB")
            return im,perf_counter(),(perf_counter()-start)*1000,self.seq
        data,received,seq=self.latest,self.received,self.seq
        im=Image.open(BytesIO(base64.b64decode(data))).convert("RGB")
        if im.size!=(1280,900): im=im.resize((1280,900),Image.Resampling.BILINEAR)
        return im,received,(perf_counter()-start)*1000,seq
    def close(self):
        self.active=False
        try:self.cdp.send("Page.stopScreencast")
        except Exception:pass
        try:self.cdp.detach()
        except Exception:pass
