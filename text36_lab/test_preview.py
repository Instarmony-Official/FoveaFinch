"""Actual isolated Edge test of the same file opened by the Windows launcher."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];P=ROOT/'docs/text36';q=ROOT/'text36-preview.html'
errors=[];outside=[];rows=[]
with sync_playwright() as w:
    b=w.chromium.launch(channel='msedge',headless=True,args=['--disable-gpu','--mute-audio','--disable-extensions','--disable-background-networking','--disable-sync'])
    ctx=b.new_context(viewport={'width':1450,'height':1100},service_workers='block')
    def route(r):
        if r.request.url.startswith('file:'):r.continue_()
        else:outside.append('blocked_external');r.abort()
    ctx.route('**/*',route);p=ctx.new_page();p.on('pageerror',lambda e:errors.append(type(e).__name__))
    p.goto(q.as_uri(),wait_until='load');tabs=p.locator('#tabs button')
    for i in range(tabs.count()):
        tabs.nth(i).click();p.wait_for_function('Array.from(document.querySelectorAll("video")).every(v=>v.readyState>=1 && v.videoWidth>0)',timeout=10000)
        meta=p.locator('video').evaluate_all('vs=>vs.map(v=>({width:v.videoWidth,height:v.videoHeight,duration:Number.isFinite(v.duration)?v.duration:null,readyState:v.readyState}))')
        p.locator('#play').click();p.wait_for_timeout(700);times=p.locator('video').evaluate_all('vs=>vs.map(v=>v.currentTime)');assert all(x>.1 for x in times),times
        p.locator('#pause').click();assert all(p.locator('video').evaluate_all('vs=>vs.map(v=>v.paused)'))
        p.locator('#restart').click();p.wait_for_timeout(120);assert all(x<.05 for x in p.locator('video').evaluate_all('vs=>vs.map(v=>v.currentTime)'))
        assert p.locator('article.card').count()==3
        rows.append({'conditionIndex':i,'nativeUncutVideoMetadata':meta,'actualPlaybackSecondsAfter700ms':times,'pauseAndResetVerified':True,'actualVisibleScoreCards':3})
    tabs.nth(0).click();p.wait_for_timeout(200);p.screenshot(path=str(P/'preview-actual.png'),full_page=True);ctx.close();b.close()
assert not errors and not outside
(P/'preview-test.json').write_text(json.dumps({'actualHeadlessNativeEdgeFileEntry':True,'launcherFile':'Open-Text36-Preview.cmd','actualTarget':q.name,'conditions':rows,'pageErrors':errors,'outsideRequests':outside,'modelCalls':0},indent=2)+'\n',encoding='utf8')
print('Actual user-entrypoint offline viewer',len(rows),'conditions checked,',sum(len(r['nativeUncutVideoMetadata']) for r in rows),'actual videos played, reset, no page or external errors')
