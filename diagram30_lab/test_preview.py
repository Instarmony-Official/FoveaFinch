"""Verify actual local report preview from user entry page in headless Edge."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/'docs/diagram30/results/preview-data.js'
if __name__=='__main__':
 d=json.loads(DATA.read_text('utf8').strip().removeprefix('window.DIAGRAM30=').removesuffix(';'));assert len(d['tasks'])==6;out=ROOT/'proof/diagram30-viewer';out.mkdir(exist_ok=True,parents=True)
 with sync_playwright() as p:
  b=p.chromium.launch(channel='msedge',headless=True,args=['--disable-gpu','--disable-background-networking','--mute-audio'])
  try:
   c=b.new_context(viewport={'width':1440,'height':1120},service_workers='block');c.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort());g=c.new_page();errs=[];g.on('pageerror',lambda e:errs.append(str(e)));g.goto((ROOT/'diagram30-preview.html').as_uri(),wait_until='load')
   def ready(i):g.wait_for_function(f"document.getElementById('final0').dataset.ready==='{i}' && document.getElementById('final1').dataset.ready==='{i}'")
   for i,t in enumerate(d['tasks']):g.locator('#task').select_option(str(i));ready(i);assert g.locator('#title').inner_text()==t['title']
   j=next((i for i,t in enumerate(d['tasks']) if all(q['passed'] for q in t['modes']) and all(q['verifiedEdits']>=4 for q in t['modes'])),next((i for i,t in enumerate(d['tasks']) if any(q['passed'] for q in t['modes'])),0));g.locator('#task').select_option(str(j));ready(j);g.screenshot(path=str(out/'actual-workflow.png'),full_page=True);assert not errs,errs;c.close()
   c=b.new_context(viewport={'width':390,'height':844},service_workers='block');c.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort());g=c.new_page();g.goto((ROOT/'diagram30-preview.html').as_uri(),wait_until='load');ready(0);assert g.evaluate('document.documentElement.scrollWidth<=innerWidth');c.close()
  finally:b.close()
 print('Actual local user preview: all six task selections, both actual artifact panels and responsive layout verified; selected task index',j)
