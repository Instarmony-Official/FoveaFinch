"""Actual initial native preview through new user-visible local control panel. No edits."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from foveafinch_visual import VisualSession,Panel
from diagram30_lab.host import ROOT
from foveafinch_visual.anchors import now,ms
import json,hashlib,time
D=ROOT/'docs/visual39/author-tasks';P=ROOT/'proof/visual39-initial-previews';P.mkdir(exist_ok=False,parents=True)
setups=[('author-diagram','drawio',D/'tool-library-handoff/starter.drawio'),('author-raster','jspaint',D/'donation-intake/starter.png'),('dev-diagram','drawio',ROOT/'proof/diagram31-dev-v2/dev.drawio'),('dev-raster','jspaint',ROOT/'proof/editor-calibration/text37-dev.png')]
with sync_playwright() as sp:
    b=sp.chromium.launch(channel='msedge',headless=True,args=['--mute-audio','--disable-gpu','--disable-extensions','--disable-background-networking'])
    for n,app,fixture in setups:
        out=P/n;out.mkdir();st=now();s=VisualSession(out/'session',app,fixture,heartbeat_seconds=30);panel=Panel(s).start();s.start()
        try:
            s.wait_ready();p=b.new_page(viewport={'width':1400,'height':950})
            p.goto(panel.url);p.locator('#frame').wait_for(state='visible',timeout=15000);p.wait_for_timeout(150)
            im=s.screenshot();(out/'native-initial.png').write_bytes(im);p.screenshot(path=str(out/'actual-panel.png'),full_page=True);state=s.snapshot()
            (out/'preview.json').write_text(json.dumps({'task':n,'purpose':'actual user-visible initial only','nativeSha256':hashlib.sha256(im).hexdigest(),'frameId':state['frameId'],'frameWidth':state['frameWidth'],'frameHeight':state['frameHeight'],'actualSetupPanelReadyMs':ms(now()-st),'actualModelCalls':0,'actualMutations':0},indent=2)+'\n')
            print(n,'actual panel',state['frameWidth'],state['frameHeight'],flush=True);p.close()
        finally:panel.close()
    b.close()
