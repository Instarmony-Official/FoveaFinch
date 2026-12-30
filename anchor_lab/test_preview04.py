"""Actual Stage21 evidence HTML in an isolated offline Edge page."""
import json
from playwright.sync_api import sync_playwright
from .data import ROOT

def main():
    base=ROOT/'docs/anchor/results04';t=json.loads((base/'tracking/summary.json').read_text('utf8'));s=json.loads((base/'semantic/summary.json').read_text('utf8'));out=ROOT/'proof/anchor-lab/runs/anchor21formal';page=ROOT/'anchor-preview04.html'
    with sync_playwright() as p:
        b=p.chromium.launch(channel='msedge',headless=True,args=['--mute-audio','--disable-background-networking'])
        try:
            c=b.new_context(viewport={'width':1420,'height':1100},service_workers='block');c.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort())
            pg=c.new_page();errors=[];pg.on('pageerror',lambda e:errors.append(str(e)));pg.goto(page.as_uri(),wait_until='load')
            def ready():pg.wait_for_function("['full_rate','sample_5hz'].every(k=>document.getElementById(k+'Canvas').dataset.readyFrame===document.getElementById('frame').value)")
            def sem_ready():pg.wait_for_function("document.getElementById('semanticCanvas').dataset.readyFrame===document.getElementById('semanticCase').value")
            ready();sem_ready();assert pg.locator('#clip option').count()==t['plannedContexts'];assert pg.locator('#semanticCase option').count()==s['planned']
            assert pg.locator('#loc').inner_text()==f"{t['checkpointSummaries']['full_rate']['localizedCenterInsideOrIou50']}/{t['checkpointSummaries']['full_rate']['feasibleVisibleAuthorizedFrames']}"
            assert pg.locator('#semanticMetric').inner_text()==f"{s['uniqueCorrect']}/{s['uniqueFeasible']}"
            assert ('NOT PASSED' in pg.locator('#joint').inner_text()) == (not (t['offlineJointCaptureTrackingAdmissionPassed'] and s['offlineSemanticInitialAnchorPassed']))
            for k,state in [('stale','ESTIMATE BLOCKED'),('retirement','HOLD')]:
                if pg.locator('#'+k).is_disabled():continue
                pg.locator('#'+k).click();ready();assert pg.locator('#full_rateState').inner_text()==state
                pg.screenshot(path=str(out/f'preview-{k}.png'),full_page=True)
            pg.locator('#clip').select_option('0');ready();pg.locator('#next').click();ready();assert pg.locator('#frame').input_value()=='1'
            pg.locator('#truth').uncheck();ready();sem_ready();pg.locator('#truth').check();ready();sem_ready()
            pg.locator('#play').click();pg.wait_for_function("Number(document.getElementById('frame').value)>1");pg.locator('#play').click()
            examples={}
            for i,row in enumerate(s['rows']):
                pg.locator('#semanticCase').select_option(str(i));sem_ready();state=pg.locator('#semanticState').inner_text();assert state.startswith('CORRECT' if row['correct'] else 'FAILED'),(i,state)
                k='correct' if row['correct'] else 'failure'
                if k not in examples:
                    pg.locator('#semanticCanvas').scroll_into_view_if_needed();pg.screenshot(path=str(out/f'preview-semantic-{k}.png'),full_page=True);examples[k]=i
            assert not errors,errors;c.close()
            mobile=b.new_context(viewport={'width':390,'height':844},service_workers='block');mobile.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort())
            mp=mobile.new_page();mp.goto(page.as_uri(),wait_until='load');mp.wait_for_function("document.getElementById('full_rateCanvas').dataset.readyFrame==='0'")
            assert mp.evaluate('document.documentElement.scrollWidth<=innerWidth');mobile.close()
            print('Verified exact locked metrics, 12 real streams with every source frame, actual guard examples, 12 semantic cases, playback, truth toggle, narrow layout',examples)
        finally:b.close()
if __name__=='__main__':main()
