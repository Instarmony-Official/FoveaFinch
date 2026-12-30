"""User entrypoint smoke: actual CLI, real panel controls and isolated native app.
No API/model used. The fixture operations are user supplied. Native independent
checking occurs after the controller process closes.
"""
import argparse,hashlib,io,json,os,queue,subprocess,sys,threading,time,urllib.request,urllib.error
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];DEMO=ROOT/'docs/diagram32/demo'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def launch(out,extra=None):
    p=subprocess.Popen([sys.executable,'-m','foveafinch_sdk','--no-open','--out',str(out),*(extra or [])],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    q=queue.Queue()
    def read():
        for line in p.stdout:q.put(line.rstrip())
    threading.Thread(target=read,daemon=True).start()
    until=time.monotonic()+30
    while time.monotonic()<until:
        if p.poll() is not None:raise RuntimeError('CLI stopped before opening local panel')
        try:l=q.get(timeout=.4)
        except queue.Empty:continue
        if l.startswith('Open this local link'):return p,l.split(': ',1)[1]
    raise TimeoutError('CLI did not produce its local session link')
def stop(p,page):
    if p.poll() is None:
        try:
            page.once('dialog',lambda d:d.accept());page.locator('#end-session').click(timeout=3000)
        except Exception:pass
        try:p.wait(25)
        except subprocess.TimeoutExpired:
            # Exact child process only; tests normally use the user's End control.
            p.terminate();p.wait(10);raise RuntimeError('CLI did not close gracefully')
    assert p.returncode==0
def wait_text(page,selector,text,timeout=25000):
    loc=page.locator(selector);loc.wait_for();end=time.monotonic()+timeout/1000
    while time.monotonic()<end:
        if text in loc.inner_text():return
        time.sleep(.1)
    raise TimeoutError(f'Actual panel did not show {text!r} in {selector}')
def code(url,headers=None,data=None):
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers=headers or {},data=data),timeout=6) as r:return r.status
    except urllib.error.HTTPError as e:return e.code

def smoke(browser,out,scenario,record=False):
    p,url=launch(out);origin=url.split('/#',1)[0];token=url.split('/#',1)[1];video_config={"record_video_dir":str(out/"panel-recording"),"record_video_size":{"width":1152,"height":1400}} if record else {};c=browser.new_context(viewport={'width':1440,'height':1750 if record else 1050},service_workers='block',accept_downloads=True,**video_config);c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(origin+'/') or r.request.url.startswith('blob:') else r.abort());page=c.new_page();video=page.video if record else None;errs=[];page.on('pageerror',lambda e:errs.append(str(e)));page.goto(url,wait_until='domcontentloaded');results={}
    try:
        wait_text(page,'#connection','connected',35000);page.locator("#frame[data-loaded=yes]").wait_for(state="visible",timeout=12000)
        assert page.locator('#mode').inner_text().startswith('OFFLINE');assert page.locator('#calls').inner_text()=='0';assert page.locator('#verified').inner_text()=='0 / 0'
        page.screenshot(path=str(out/'panel-initial.png'),full_page=True)
        # Auth, Host and cross-origin fail closed. Browser GET static only.
        results['httpBoundary']={'noToken':code(origin+'/api/state'),'wrongToken':code(origin+'/api/state',{'X-FF-Session':'invalid'}),'wrongHost':code(origin+'/api/state',{'X-FF-Session':token,'Host':'evil.example'}),'wrongOrigin':code(origin+'/api/action',{'X-FF-Session':token,'Origin':'https://example.invalid','Content-Type':'application/json'},b'{"action":"cancel"}'),'wrongApiPath':code(origin+'/api/arbitrary',{'X-FF-Session':token})}
        assert results['httpBoundary']=={'noToken':403,'wrongToken':403,'wrongHost':403,'wrongOrigin':403,'wrongApiPath':404}
        page.locator('#authorize').click();wait_text(page,'#pending','3')
        page.locator('#step').click();wait_text(page,'#verified','1 / 1');wait_text(page,'#pending','2');page.screenshot(path=str(out/'panel-first-verified.png'),full_page=True)
        if scenario=='revised':
            page.locator('#export').click();wait_text(page,'#export-status','Saved actual editable native artifact',12000);assert (out/'export-01.drawio').is_file()
            page.locator('#load-revision').click();assert page.locator('#retention input:checked').count()==1;page.screenshot(path=str(out/'panel-retain-review.png'),full_page=True)
            page.locator('#revise').click();wait_text(page,'#version','v2');wait_text(page,'#verified','2 / 2');wait_text(page,'#pending','0');wait_text(page,'#proposal','No current proposal')
            # Actual retained action completed while waiting for user-supplied
            # new typed plan, not fake model inference. Old public edge never runs.
            page.screenshot(path=str(out/'panel-retained-complete.png'),full_page=True)
            page.locator('#prepare').click();wait_text(page,'#proposal','Rights Check → Private Vault');assert page.locator('#verified').inner_text()=='2 / 2'
            page.locator('#authorize').click();wait_text(page,'#pending','2');page.locator('#run').click();wait_text(page,'#verified','4 / 4');wait_text(page,'#pending','0')
        else:
            page.locator('#cancel').click();wait_text(page,'#version','v2');wait_text(page,'#run-status','Cancelled');assert page.locator('#run').is_disabled();time.sleep(.8);assert page.locator('#verified').inner_text()=='1 / 1'
        page.locator('#export').click();
        expected=out/('export-02.drawio' if scenario=='revised' else 'export-01.drawio');
        deadline=time.monotonic()+20
        while not expected.exists() and time.monotonic()<deadline:time.sleep(.1)
        assert expected.exists(),'Second ordinary native Save As failed'
        wait_text(page,'#export-status','Saved actual editable native artifact',12000);page.screenshot(path=str(out/'panel-final.png'),full_page=True)
        with page.expect_download(timeout=10000) as d:page.locator('#download').click()
        d.value.save_as(str(out/'panel-downloaded.drawio'));assert sha(out/'panel-downloaded.drawio')==sha(expected)
        results['downloadedNativeSha256']=sha(out/'panel-downloaded.drawio');results['uiErrors']=errs;assert not errs
        # Responsive user panel in a second isolated headless context, no active actions.
        m=browser.new_context(viewport={'width':390,'height':844},service_workers='block');m.route('**/*',lambda r:r.continue_() if r.request.url.startswith(origin+'/') or r.request.url.startswith('blob:') else r.abort());g=m.new_page();g.goto(url,wait_until='domcontentloaded');wait_text(g,'#connection','connected');g.locator('html[data-overflow=no]').wait_for(timeout=5000);g.screenshot(path=str(out/'panel-mobile.png'),full_page=True);m.close()
    finally:
        try:stop(p,page)
        finally:c.close()
    if video:
        target=out/'actual-offline-studio.webm';video.save_as(str(target));results['actualUncutPanelRecording']={'file':target.name,'bytes':target.stat().st_size,'sha256':sha(target),'zeroInference':True}
    log=json.loads((out/'session-log.json').read_bytes());assert log['actualModelCalls']==0 and log['actualNativeSharedDesktopInput']==0 and log['actualCloseCompleted'] is True
    # Trace invariant: no old-version admission after revision/cancel.
    events=log['events'];rev=next(e for e in events if e['kind']==('user_revision' if scenario=='revised' else 'user_cancel'))
    assert all(e['version']==rev['version'] for e in events if e['kind']=='physical_macro_admitted' and e['actualNs']>rev['invalidatedNs'])
    assert not any(t['status']=='admitted' for t in log['tickets'])
    results.update({'actualPhysicalAdmissions':sum(e['kind']=='physical_macro_admitted' for e in events),'verifiedOperations':sum(z['ok'] for z in log['edits']),'actualModelCalls':0,'actualVersionInvalidation':rev,'actualSessionClosed':True})
    subprocess.run([sys.executable,str(DEMO/'check_demo.py'),'--native',str(out/'panel-downloaded.drawio'),'--scenario',scenario,'--output',str(out/'independent-native-score.json')],check=True,stdout=subprocess.DEVNULL)
    native=json.loads((out/'independent-native-score.json').read_bytes());results['independentNativeScore']=native
    # Checker independently writes exact pass result; validate exit and explicit pass if offered.
    assert native.get('nativePass',native.get('pass',native.get('passed',False))) is True,native
    (out/'ui-test.json').write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n','utf8')
    print(scenario,'actual CLI/panel, native independent pass',results['verifiedOperations'],'model calls 0',results['downloadedNativeSha256'],flush=True)
def disconnect_smoke(browser,out):
    p,url=launch(out);origin=url.split('/#',1)[0];c=browser.new_context(service_workers='block');c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(origin+'/') or r.request.url.startswith('blob:') else r.abort());page=c.new_page()
    try:
        page.goto(url,wait_until='domcontentloaded');wait_text(page,'#connection','connected',35000)
        page.locator('#authorize').click();wait_text(page,'#pending','3')
        c.close();time.sleep(10)
        # Reopening the user panel must not re-arm the revoked scope.
        c=browser.new_context(service_workers='block');c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(origin+'/') or r.request.url.startswith('blob:') else r.abort());page=c.new_page();page.goto(url,wait_until='domcontentloaded')
        wait_text(page,'#run-status','Cancelled',15000);wait_text(page,'#pending','0');assert page.locator('#verified').inner_text()=='0 / 0' and page.locator('#run').is_disabled()
        page.screenshot(path=str(out/'actual-panel-reconnect-revoked.png'),full_page=True)
    finally:
        try:stop(p,page)
        finally:c.close()
    log=json.loads((out/'session-log.json').read_bytes());assert log['actualModelCalls']==0 and not log['edits'] and log['actualCloseCompleted'];assert any(e['kind']=='panel_heartbeat_revoked' for e in log['modelEvents'])
    (out/'disconnect-test.json').write_text(json.dumps({'actualBrowserPanelClosed':True,'actualDefaultHeartbeatSeconds':8,'actualReconnectedPanelStillCancelled':True,'actualPhysicalAdmissions':0,'actualModelCalls':0,'sessionClosed':True},indent=2)+'\n','utf8')
    print('Actual browser disconnect/reconnect revoked authorized queue, no input',flush=True)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True);ns=a.parse_args();out=Path(ns.output).resolve();out.mkdir(exist_ok=False,parents=True)
    with sync_playwright() as p:
        b=p.chromium.launch(channel='msedge',headless=True,args=['--disable-gpu','--disable-background-networking','--mute-audio'])
        try:
            smoke(b,out/'revised','revised');smoke(b,out/'cancelled','cancelled');disconnect_smoke(b,out/'disconnected')
        finally:b.close()
    print('Actual offline native user-entrypoint tests completed',flush=True)
