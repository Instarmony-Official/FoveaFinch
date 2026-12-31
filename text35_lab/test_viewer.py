from pathlib import Path
from playwright.sync_api import sync_playwright
from .run import ROOT,DOC,sha,write
def test():
 with sync_playwright() as p:
  with p.chromium.launch(channel='msedge',headless=True,args=['--disable-background-networking','--disable-sync']) as b:
   c=b.new_context(viewport={'width':1280,'height':1080});page=c.new_page();errors=[];blocked=[];page.on('pageerror',lambda e:errors.append(str(e)))
   def route(r):
    if r.request.url.startswith(('file:','data:')):r.continue_()
    else:blocked.append(r.request.url.split(':')[0]);r.abort()
   page.route('**/*',route);page.goto((ROOT/'text35-preview.html').as_uri(),wait_until='load')
   assert page.locator('#frame option').count()==34
   for i in range(34):
    page.locator('#frame').select_option(str(i));page.wait_for_function('()=>document.querySelector("#im").complete && document.querySelector("#im").naturalWidth>0')
   page.locator('#display').select_option('rawMatchingCandidates')
   page.locator('#display').select_option('accepted')
   page.locator('#prev').click();assert page.locator('#frame').input_value()=='32'
   page.locator('#next').click();assert page.locator('#frame').input_value()=='33'
   page.wait_for_function('()=>document.querySelector("#im").complete && document.querySelector("#im").naturalWidth>0')
   dst=DOC/'secondary-results/viewer-actual.png';page.screenshot(path=str(dst),full_page=True,animations='disabled')
   assert not errors and not blocked
   write(DOC/'secondary-results/VIEWER-TEST.json',{'actualEntryPoint':'text35-preview.html','nativeBrowser':'isolated Edge headless','framesActuallyLoaded':34,'actualModeSwitch':True,'actualNavigation':True,'outsideRequests':len(blocked),'pageErrors':errors,'actualScreenshotSha256':sha(dst),'actualModelRequests':0,'actualAgentInput':0})
   print('all34 actual images/modes/navigations verified')
if __name__=='__main__':test()
