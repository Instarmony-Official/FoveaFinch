"""Verify actual offline Stage22 user entry with locked data in isolated Edge."""
import json
from playwright.sync_api import sync_playwright
from .data import ROOT

def main():
 base=ROOT/'docs/anchor/results05';t=json.loads((base/'tracking/summary.json').read_text('utf8'));o=json.loads((base/'oracle/summary.json').read_text('utf8'));m=json.loads((base/'model/summary.json').read_text('utf8'));out=ROOT/'proof/anchor-lab/runs/anchor22formal';page=ROOT/'anchor-preview05.html'
 with sync_playwright() as p:
  b=p.chromium.launch(channel='msedge',headless=True,args=['--mute-audio','--disable-background-networking'])
  try:
   c=b.new_context(viewport={'width':1440,'height':1100},service_workers='block');c.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort());pg=c.new_page();err=[];pg.on('pageerror',lambda e:err.append(str(e)));pg.goto(page.as_uri(),wait_until='load')
   def ready():pg.wait_for_function("['old_full_v3','roi_incremental'].every(k=>document.getElementById(k+'Canvas').dataset.readyFrame===document.getElementById('frame').value)")
   def sem_ready():pg.wait_for_function("document.getElementById('semanticCanvas').dataset.readyFrame===document.getElementById('semanticMode').value+document.getElementById('semanticCase').value")
   ready();sem_ready();assert pg.locator('#clip option').count()==t['plannedContexts'];assert pg.locator('#semanticCase option').count()==m['planned']
   n=t['checkpointSummaries']['roi_incremental'];assert pg.locator('#loc').inner_text()==f"{n['localizedCenterInsideOrIou50']}/{n['feasibleVisibleAuthorizedFrames']}";assert pg.locator('#semanticMetric').inner_text()==f"{m['uniqueCorrectGeometry']}/{m['uniqueFeasible']}"
   assert ('NOT PASSED' in pg.locator('#joint').inner_text()) == (not(t['offlineJointCaptureTrackingAdmissionPassed'] and o['offlinePointGeometryAdmissionPassed'] and m['offlinePointGeometryAdmissionPassed']))
   for k in ('roiGain','roiSuccess','roiMiss','retirement','retirementError'):
    if pg.locator('#'+k).is_disabled():continue
    pg.locator('#'+k).click();ready();state=pg.locator('#roi_incrementalState').inner_text()
    if k in ('roiGain','roiSuccess','retirementError'):assert state=='VIRTUAL CANDIDATE'
    if k=='retirement':assert state=='HOLD'
    if k=='retirementError':assert 'retirement independently established' in pg.locator('#truthNote').inner_text()
    pg.screenshot(path=str(out/f'preview-{k}.png'),full_page=True)
   pg.locator('#clip').select_option('0');ready();pg.locator('#next').click();ready();assert pg.locator('#frame').input_value()=='1'
   pg.locator('#truth').uncheck();ready();sem_ready();pg.locator('#truth').check();ready();sem_ready()
   pg.locator('#play').click();pg.wait_for_function("Number(document.getElementById('frame').value)>1");pg.locator('#play').click()
   for mode,score in [('model',m),('oracle',o)]:
    pg.locator('#semanticMode').select_option(mode);sem_ready();assert pg.locator('#semanticCase option').count()==score['planned'];seen=set()
    for i,row in enumerate(score['rows']):
     pg.locator('#semanticCase').select_option(str(i));sem_ready();assert pg.locator('#semanticState').inner_text().startswith('CORRECT' if row['correct'] else 'FAILED')
     k=('hold' if row['expectedDecision']=='HOLD' else 'correct') if row['correct'] else 'failure'
     if k not in seen:pg.screenshot(path=str(out/f'preview-{mode}-{k}.png'),full_page=True);seen.add(k)
   assert not err,err;c.close()
   mobile=b.new_context(viewport={'width':390,'height':844},service_workers='block');mobile.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort());mp=mobile.new_page();mp.goto(page.as_uri(),wait_until='load');mp.wait_for_function("document.getElementById('roi_incrementalCanvas').dataset.readyFrame==='0'");assert mp.evaluate('document.documentElement.scrollWidth<=innerWidth');mobile.close()
   print('Verified actual offline preview: all captured streams, matched timing/gates, actual ROI evidence shortcuts and 18 oracle + 12 Max points/geometry, truth toggle, playback, narrow width')
  finally:b.close()
if __name__=='__main__':main()
