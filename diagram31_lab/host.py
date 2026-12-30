"""Isolated native editor, raw actual browser recording for each trial. No DOM app inspection."""
from diagram30_lab.host import BoardHost,ROOT
from urllib.parse import urlsplit,quote
from pathlib import Path
from diagram30_lab.executor import now,ms
import hashlib
class RecordedBoardHost(BoardHost):
    def launch_trial(self,starter,out):
        assert self.ctx is None
        self.out=Path(out);d=self.out/'recordings';d.mkdir()
        self.ctx=self.b.new_context(viewport={'width':1536,'height':1000},device_scale_factor=1,color_scheme='light',service_workers='block',accept_downloads=True,record_video_dir=str(d),record_video_size={'width':1152,'height':750});self.blocked=0
        def route(r):
            p=urlsplit(r.request.url)
            if p.scheme=='http' and p.hostname=='127.0.0.1' and p.port==self.port:r.continue_()
            else:self.blocked+=1;r.abort()
        self.ctx.route('**/*',route);self.page=self.ctx.new_page();url=f'http://127.0.0.1:{self.port}/?offline=1&local=1&lockdown=1&pwa=0&mode=device&gapi=0&od=0&gh=0&gl=0&db=0&tr=0&lang=en'
        # Official initial raw diagram location hash: fixture setup only.
        url+='#R'+quote(Path(starter).read_text('utf8'),safe='')
        self.recordingStartNs=now();self.page.goto(url,wait_until='load',timeout=25000);self.page.wait_for_timeout(900)
    def finish_trial(self):
        if not self.ctx:return None
        v=self.page.video;self.ctx.close();self.ctx=None;end=now()
        raw=Path(v.path());dst=self.out/'actual-browser.webm';assert raw.is_file() and raw.stat().st_size>500 and not dst.exists();raw.rename(dst)
        return {'file':'actual-browser.webm','bytes':dst.stat().st_size,'sha256':hashlib.sha256(dst.read_bytes()).hexdigest(),'actualUncutBrowserRecording':True,'recordedViewport':[1152,750],'browserPageLoadStartNs':self.recordingStartNs,'contextClosedNs':end,'actualContextWallMs':ms(end-self.recordingStartNs)}
