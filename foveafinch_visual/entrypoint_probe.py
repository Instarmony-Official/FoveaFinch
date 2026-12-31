"""Exercise the actual Windows launcher; no normal desktop foreground/tab.

The runner reads the local ephemeral panel URL only in process memory.
It opens the actual panel in its own headless test browser, not the user's
default browser. It never persists the session capability, stdout or URL.
"""
import subprocess,threading,queue,time,json,sys,os
from pathlib import Path
from playwright.sync_api import sync_playwright
from diagram30_lab.host import ROOT
from foveafinch_visual.anchors import now,ms
from foveafinch_visual.ui_rehearsal import dump
def one(b,root,app):
    out=root/app;out.mkdir();q=queue.Queue();t=now()
    proc=subprocess.Popen(['cmd.exe','/d','/c','Open-FoveaFinch-Visual.cmd','--app',app,'--no-open','--out',str((out/'session').resolve())],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1,creationflags=subprocess.CREATE_NO_WINDOW)
    def lines():
        for line in iter(proc.stdout.readline,''):q.put(line)
        q.put(None)
    threading.Thread(target=lines,daemon=True).start()
    page=None;url=None
    try:
        end=time.monotonic()+30
        while time.monotonic()<end and proc.poll() is None:
            try:line=q.get(timeout=.5)
            except queue.Empty:continue
            if line is None:break
            if line.startswith('Private local panel (do not share session link): '):
                url=line.split(': ',1)[1].strip();break
        if not url or not url.startswith('http://127.0.0.1:'):raise RuntimeError('Actual launcher did not expose local panel')
        page=b.new_page(viewport={'width':1550,'height':1050});page.goto(url);page.locator('#frame').wait_for(state='visible',timeout=25000);page.wait_for_timeout(300)
        page.screenshot(path=str(out/'actual-launcher-panel.png'),full_page=True)
        dt=ms(now()-t);page.locator('#close').click(timeout=10000);proc.stdin.write('\n');proc.stdin.flush()
        proc.wait(timeout=30)
        sess=json.loads((out/'session/session-log.json').read_bytes())
        result={'app':app,'actualWindowsLauncherInvoked':True,'actualPrivatePanelReady':True,'actualLauncherReadyMs':dt,'actualClosed':sess['actualCloseCompleted'],'actualModelCalls':sess['actualModelCalls'],'actualNativeMutations':len(sess['edits']),'actualSharedDesktopInput':sess['actualSharedDesktopInput'],'actualLauncherExitCode':proc.returncode,'testUsesNoOpenHeadlessPanel':True,'normalVisibleBrowserLaunchNotTested':True,'outsideBrowserRequestsBlocked':sess['outsideBrowserRequestsBlocked']}
        assert proc.returncode==0 and sess['actualCloseCompleted'] and sess['actualModelCalls']==0 and not sess['edits']
        dump(out/'result.json',result);print(app,result,flush=True)
    finally:
        if page:page.close()
        if proc.poll() is None:
            # Only our owned launcher invocation, and only after trying panel close.
            try:proc.stdin.write('\n');proc.stdin.flush();proc.wait(timeout=12)
            except Exception:proc.terminate();proc.wait(timeout=6)
def main():
    p=Path(sys.argv[1]).resolve();p.mkdir(parents=True,exist_ok=False)
    with sync_playwright() as sp:
        b=sp.chromium.launch(channel='msedge',headless=True,args=['--mute-audio','--disable-gpu','--disable-extensions','--disable-background-networking'])
        try:
            for app in ('drawio','jspaint'):one(b,p,app)
        finally:b.close()
if __name__=='__main__':main()
