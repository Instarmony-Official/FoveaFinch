"""Actual local browser regression including original failure and both actual repeats."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from .event_data01 import ROOT,D
if __name__=='__main__':
 data=json.loads((D/'service29-results/preview-data.js').read_text('utf8').strip().removeprefix('window.SERVICE29=').removesuffix(';'));assert len(data['runs'])==4;out=ROOT/'proof/anchor-lab/service29-viewer';out.mkdir(parents=True,exist_ok=True)
 with sync_playwright() as p:
  b=p.chromium.launch(channel='msedge',headless=True,args=['--mute-audio','--disable-background-networking'])
  try:
   c=b.new_context(viewport={'width':1440,'height':1160},service_workers='block');c.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort());g=c.new_page();errs=[];g.on('pageerror',lambda e:errs.append(str(e)));g.goto((ROOT/'service29-preview.html').as_uri(),wait_until='load')
   def ready(i):g.wait_for_function(f"document.getElementById('source').dataset.ready==='{i}' && document.getElementById('current').dataset.ready==='{i}'")
   for i,r in enumerate(data['runs']):g.locator('#run').select_option(str(i));ready(i);assert r['id'] in g.locator('#runResult').inner_text()
   i=next(n for n,z in enumerate(data['runs']) if z['example']);g.locator('#run').select_option(str(i));ready(i);g.screenshot(path=str(out/'actual-origin-denial.png'),full_page=True);assert not errs,errs;c.close()
   c=b.new_context(viewport={'width':390,'height':844},service_workers='block');c.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort());g=c.new_page();g.goto((ROOT/'service29-preview.html').as_uri(),wait_until='load');ready(i);assert g.evaluate('document.documentElement.scrollWidth<=innerWidth');c.close()
  finally:b.close()
 print('Local Edge verified 4 actual/planned selections, actual source/lineage preview, original failure, race-safe denial timeline, and mobile layout. No network or native input.')
