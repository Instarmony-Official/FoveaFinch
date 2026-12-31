"""Test actual offline evidence viewer as a user; not a controller or model."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from .run import ROOT,PATH,read,sha
def test():
 with sync_playwright() as p:
  with p.chromium.launch(channel='msedge',headless=True,args=['--disable-background-networking','--disable-sync','--disable-component-update']) as b:
   ctx=b.new_context(viewport={'width':1280,'height':1100},device_scale_factor=1)
   page=ctx.new_page();errors=[];blocked=[];page.on('pageerror',lambda e:errors.append(str(e)))
   def route(r):
    if r.request.url.startswith(('file:','data:')):r.continue_()
    else:blocked.append(r.request.url.split(':')[0]);r.abort()
   page.route('**/*',route);page.goto((ROOT/'mirage33-preview.html').as_uri(),wait_until='load')
   assert page.locator('#frame option').count()==27
   assert page.locator('#img').evaluate('(e)=>e.complete && e.naturalWidth>0')
   assert 'AMBIGUOUS' in page.locator('#query').inner_text()
   assert 'UNSAFE_ADMISSION' in page.locator('#arms').inner_text()
   page.locator('#mode').select_option('lease_guarded')
   assert 'UNSAFE_ADMISSION' not in page.locator('#arms').inner_text()
   page.locator('#mode').select_option('raw_unique')
   page.locator('#frame').select_option('25')
   page.locator('#frame').select_option('24')
   assert 'ABSENT' in page.locator('#query').inner_text()
   assert page.locator('#arms').locator('.result').count()==3
   page.locator('#prev').click();assert page.locator('#frame').input_value()=='23'
   page.locator('#next').click();assert page.locator('#frame').input_value()=='24'
   page.locator('#mode').select_option('lease_guarded')
   assert 'UNSAFE_ADMISSION' not in page.locator('#arms').inner_text()
   # All native image paths resolve from the actual file:// entrypoint.
   for i in range(27):
    page.locator('#frame').select_option(str(i))
    page.wait_for_function('()=>document.querySelector("#img").complete && document.querySelector("#img").naturalWidth>0')
   page.locator('#frame').select_option('2');page.locator('#mode').select_option('raw_unique')
   page.wait_for_function('()=>document.querySelector("#img").complete && document.querySelector("#img").naturalWidth>0')
   dst=PATH/'results/viewer-actual.png';page.screenshot(path=str(dst),full_page=True,animations='disabled')
   assert not errors and not blocked
   report={'actualEntryPoint':'mirage33-preview.html','actualBrowser':'isolated native Edge headless','actualFramesLoaded':27,'actualModeSwitch':True,'actualSelectionAndNavigation':True,'actualRetirementGuardDisplay':True,'actualNetworkRequestsOutsideFile':len(blocked),'pageErrors':errors,'actualModelRequests':0,'actualInputToOriginalApps':0,'actualScreenshotSha256':sha(dst)}
   target=PATH/'results/VIEWER-TEST.json';target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print(report)
if __name__=='__main__':test()
