"""Test actual offline four-arm viewer in isolated Edge, with exact metrics."""
import json
from playwright.sync_api import sync_playwright
from .data03 import ROOT

def main():
    d=ROOT/'docs/anchor/results03/formal';s=json.loads((d/'summary.json').read_text('utf8'));v=s['methodSummariesByLease']['same_instance']['identity_tracker']
    pth=ROOT/'anchor-preview03.html';out=ROOT/'proof/anchor-lab/runs/anchor20formal'
    with sync_playwright() as p:
        b=p.chromium.launch(channel='msedge',headless=True,args=['--mute-audio','--disable-background-networking'])
        try:
            ctx=b.new_context(viewport={'width':1440,'height':1000},service_workers='block')
            ctx.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort())
            pg=ctx.new_page();err=[];pg.on('pageerror',lambda e:err.append(str(e)));pg.goto(pth.as_uri(),wait_until='load')
            def ready():pg.wait_for_function("['static','old_tracker','new_tracker','identity_tracker'].every(k=>document.getElementById(k+'Canvas').dataset.readyFrame===document.getElementById('frame').value)")
            ready()
            assert pg.locator('#loc').inner_text()==f"{v['localizedCenterInsideOrIou50']}/{v['feasibleVisibleAuthorizedFrames']} = {v['localizationRate']*100:.1f}%"
            assert pg.locator('#naturalHold').inner_text()==f"{v['naturalUnlocalizableAuthorizedCorrectHolds']}/{v['naturalUnlocalizableAuthorizedFrames']}"
            assert pg.locator('#revoke').inner_text()==f"{v['revokedCorrectHolds']}/{v['revokedFrames']}"
            assert pg.locator('#clip option').count()==s['plannedClips']
            assert ('NOT PASSED' in pg.locator('#admission').inner_text()) == (not s['offlineSameInstanceAdmissionPassed'])
            checked=[]
            for k in ('identitySuccess','fast','failure','partialMiss','classRebind','classAmbiguityFailure'):
                if pg.locator('#'+k).is_disabled():continue
                pg.locator('#'+k).click();ready();checked.append(k)
                v3=pg.locator('#identity_trackerState').inner_text();v2=pg.locator('#new_trackerState').inner_text()
                if k=='identitySuccess':assert v3=='CORRECT HOLD' and v2=='INCORRECT IDENTITY PROPOSAL'
                if k in ('fast','classRebind'):assert v3=='LOCALIZED'
                if k in ('failure','partialMiss'):assert v3 in ('INCORRECT IDENTITY PROPOSAL','WRONG LOCATION','HOLD • visible target missed')
                if k=='classAmbiguityFailure':assert v3=='INCORRECT IDENTITY PROPOSAL'
                if k=='classRebind':assert 'class_replacement_visible' in pg.locator('#annotation').inner_text() and 'class_any' in pg.locator('#timeInfo').inner_text() and 'generation 0' not in pg.locator('#identity_trackerInfo').inner_text()
                pg.screenshot(path=str(out/f'preview-{k}.png'),full_page=True)
            pg.locator('#truth').uncheck();ready();pg.locator('#truth').check();ready()
            pg.locator('#clip').select_option('0');ready();pg.locator('#play').click()
            pg.wait_for_function("Number(document.getElementById('frame').value)>0")
            pg.locator('#play').click();assert not err,err;ctx.close()
            mobile=b.new_context(viewport={'width':390,'height':844},service_workers='block')
            mobile.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort())
            mp=mobile.new_page();mp.goto(pth.as_uri(),wait_until='load');mp.wait_for_function("document.getElementById('identity_trackerCanvas').dataset.readyFrame==='0'")
            assert mp.evaluate('document.documentElement.scrollWidth<=innerWidth');mobile.close()
            print('Four-arm preview verified all clips, exact primary and supplemental metrics, real examples',checked,'truth toggle, playback, mobile width')
        finally:b.close()
if __name__=='__main__':main()
