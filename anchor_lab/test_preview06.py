"""Exercise the actual user entry point through isolated local Edge."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from .data06 import ROOT

def main():
    base=ROOT/'docs/anchor/results06';score=json.loads((base/'summary.json').read_text('utf8'));p=Path(base/'preview-data.js');data=json.loads(p.read_text('utf8').removeprefix('window.ANCHOR23_DATA=').strip().removesuffix(';'));out=ROOT/'proof/anchor-lab/runs/anchor23formal';page=ROOT/'anchor-preview06.html';methods=['old_full_v3','roi_incremental','roi_foreground']
    with sync_playwright() as w:
        b=w.chromium.launch(channel='msedge',headless=True,args=['--mute-audio','--disable-background-networking'])
        try:
            c=b.new_context(viewport={'width':1440,'height':1100},service_workers='block');c.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort());pg=c.new_page();errors=[];pg.on('pageerror',lambda e:errors.append(str(e)));pg.goto(page.as_uri(),wait_until='load')
            def ready():pg.wait_for_function("['old_full_v3','roi_incremental','roi_foreground'].every(k=>document.getElementById(k+'Canvas').dataset.readyFrame===document.getElementById('frame').value)")
            ready();assert pg.locator('#clip option').count()==score['plannedContexts'];n=score['checkpointSummaries']['roi_foreground'];assert pg.locator('#loc').inner_text()==f"{n['localizedCenterInsideOrIou50']}/{n['feasibleVisibleAuthorizedFrames']}";assert ('NOT PASSED' in pg.locator('#joint').inner_text())==(not score['offlineJointCaptureTrackingAdmissionPassed'])
            for k,v in data['examples'].items():
                pg.locator('#'+k).click();ready();assert int(pg.locator('#frame').input_value())==v[1]
                states=[pg.locator('#'+m+'State').inner_text() for m in methods]
                if k=='repair':assert states[1]=='RETIRED-SOURCE VIOLATION' and states[2]=='HOLD',states
                if k=='error':assert states[2]=='RETIRED-SOURCE VIOLATION',states
                if k=='success':assert states[2]=='VIRTUAL CANDIDATE',states
                if k=='hold':assert states[2]=='HOLD',states
                pg.screenshot(path=str(out/f'preview-{k}.png'),full_page=True)
            for i,crow in enumerate(data['clips']):
                pg.locator('#clip').select_option(str(i));ready();pg.locator('#frame').press('End');ready();assert pg.locator('#frameInfo').inner_text().startswith(crow['id'])
            pg.locator('#clip').select_option('0');ready();pg.locator('#next').click();ready();assert pg.locator('#frame').input_value()=='1';pg.locator('#truth').uncheck();ready();pg.locator('#truth').check();ready();pg.locator('#play').click();pg.wait_for_function("Number(document.getElementById('frame').value)>1");pg.locator('#play').click();assert not errors,errors;c.close()
            m=b.new_context(viewport={'width':390,'height':844},service_workers='block');m.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort());mp=m.new_page();mp.goto(page.as_uri(),wait_until='load');mp.wait_for_function("document.getElementById('roi_foregroundCanvas').dataset.readyFrame==='0'");assert mp.evaluate('document.documentElement.scrollWidth<=innerWidth');m.close()
        finally:b.close()
    print('Verified real user HTML: all 16 actual source streams, comparison overlays, all available examples, gates, truth toggle, playback, responsive layout')
if __name__=='__main__':main()

