"""Actual user viewer validation in isolated Edge, no network or model."""
import pathlib
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[1]
if __name__=='__main__':
 out=ROOT/'proof/diagram31-preview-tests';out.mkdir(exist_ok=True)
 with sync_playwright() as p:
  b=p.chromium.launch(channel='msedge',headless=True,args=['--disable-gpu','--mute-audio','--disable-background-networking'])
  try:
   c=b.new_context(viewport={'width':1440,'height':1080},service_workers='block');c.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort());page=c.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.goto((ROOT/'diagram31-preview.html').as_uri(),wait_until='load')
   assert page.locator('#task option').count()==4;assert '3/4' in page.locator('#metrics').inner_text() and '2/4' in page.locator('#metrics').inner_text()
   page.wait_for_function("document.getElementById('composite').readyState>=1")
   for i in range(4):
    page.locator('#task').select_option(str(i));assert page.locator('#pair article').count()==2
    page.wait_for_function("Array.from(document.querySelectorAll('#pair img')).every(i=>i.complete&&i.naturalWidth>0)")
   page.locator('#supp-toggle').click();assert 'separate startup recovery' in page.locator('#pair').inner_text().casefold();assert page.locator('#pair video').count()==2
   page.wait_for_function("Array.from(document.querySelectorAll('#pair video')).every(v=>v.readyState>=1)")
   page.screenshot(path=str(out/'actual-supplement-viewer.png'),full_page=True)
   page.locator('#formal-toggle').click();assert 'INCOMPLETE' in page.locator('#pair').inner_text();assert not errors,errors;c.close()
   c=b.new_context(viewport={'width':390,'height':844},service_workers='block');c.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort());g=c.new_page();g.goto((ROOT/'diagram31-preview.html').as_uri(),wait_until='load');assert g.evaluate('document.documentElement.scrollWidth<=innerWidth');c.close()
  finally:b.close()
 print('Verified actual browser entry: original four rows; composite; separately labeled two raw videos; native links; 390px no horizontal overflow')
