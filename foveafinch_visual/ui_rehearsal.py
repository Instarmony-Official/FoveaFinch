"""Exercise shipped panel through real browser UI, never native-app DOM."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import time,json,hashlib,sys
from foveafinch_visual import VisualSession,Panel
from foveafinch_visual.anchors import now,ms
from diagram30_lab.host import ROOT
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def dump(path,x):Path(path).write_text(json.dumps(x,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8')
class UI:
    def __init__(self,browser,out,app,starter,goal,config=None,mode='layered_async',video=False):
        self.out=Path(out);self.out.mkdir(parents=True,exist_ok=False);self.started=now();self.actions=[];self.s=VisualSession(self.out/'session',app,starter,goal,config,mode=mode,heartbeat_seconds=30);self.panel=Panel(self.s).start();self.s.start()
        self.ctx=browser.new_context(viewport={'width':1550,'height':1050},accept_downloads=True,**({'record_video_dir':str(self.out/'recording'),'record_video_size':{'width':1550,'height':1050}} if video else {}))
        self.p=self.ctx.new_page()
        self.s.wait_ready();self.p.goto(self.panel.url);self.p.locator('#frame').wait_for(state='visible',timeout=15000);self.p.wait_for_timeout(400)
        self.actions.append({'kind':'actual_panel_ready','actualNs':now(),'elapsedMs':ms(now()-self.started)})
        (self.out/'initial-native.png').write_bytes(self.s.screenshot());self.screen('initial-panel')
    def screen(self,name):self.p.screenshot(path=str(self.out/(name+'.png')),full_page=False)
    def wait(self,fn,reason,timeout=20):
        until=time.monotonic()+timeout
        while time.monotonic()<until:
            z=self.s.snapshot()
            if fn(z):return z
            if z['status']=='error':raise RuntimeError('Native session error')
            self.p.wait_for_timeout(120)
        raise RuntimeError(reason)
    def click(self,id):self.p.locator('#'+id).click(timeout=12000)
    def field(self,id,value):self.p.locator('#'+id).fill(str(value))
    def choose(self,id,label,box,allowed,replace=False):
        t=now();s=self.s.snapshot();self.p.locator('#frame').scroll_into_view_if_needed();self.p.wait_for_timeout(330);rect=self.p.locator('#frame').bounding_box()
        def pt(x,y):return [rect['x']+x*rect['width']/s['frameWidth'],rect['y']+y*rect['height']/s['frameHeight']]
        a,b=pt(box[0]+.15,box[1]+.15),pt(box[2]-.15,box[3]-.15)
        self.p.mouse.move(*a);self.p.mouse.down();self.p.mouse.move(*b,steps=7);self.p.mouse.up()
        # Exact rectangle exposed as user-facing fine adjustment; no API bypass.
        for k,n in zip(('left','top','right','bottom'),box):self.field('box-'+k,n)
        self.click('adjust-box')
        self.field('target-id',id);self.field('target-label',label)
        self.p.locator('#replace-target').set_checked(replace)
        for c in s['capabilities']:self.p.locator('#capabilities input[value="'+c+'"]').set_checked(c in allowed)
        self.screen('select-'+id+('-reconfirm' if replace else ''))
        prior=len(self.s.anchors.events);self.click('confirm-target')
        z=self.wait(lambda x:len(self.s.anchors.events)>prior and any(a['id']==id and a['box']==box for a in x['anchors']),'Panel confirmation not accepted',12)
        self.actions.append({'kind':'explicit_panel_reconfirm' if replace else 'explicit_panel_confirm','target':id,'label':label,'box':box,'allowed':allowed,'actualStartedNs':t,'actualCompletedNs':now(),'elapsedMs':ms(now()-t),'version':z['version']})
        self.p.wait_for_timeout(360)
    def prepare(self,ops,origin='manual_supplied'):
        t=now();d=self.p.locator('#manual-section')
        if d.get_attribute('open') is None:d.locator('summary').click()
        self.field('manual-operations',json.dumps(ops));self.p.locator('#manual-origin').select_option(origin);self.click('prepare')
        z=self.wait(lambda x:bool(x['proposal']),'Manual proposal did not appear')
        self.actions.append({'kind':'actual_panel_prepare','elapsedMs':ms(now()-t),'origin':origin,'proposal':z['proposal']});return z['proposal']
    def ask(self):
        self.click('ask-model');return self.wait(lambda x:bool(x['proposal']) or x['modelState'] in ('failed_no_retry','empty_no_action','invalid_or_superseded_proposal','stale_response_discarded'),'Model returned no recorded outcome',135)
    def approve(self,review):
        t=now();p=self.s.snapshot()['proposal'];assert p
        self.p.locator('#approve').scroll_into_view_if_needed();self.screen('review-'+p['id'])
        if not review(p['operations']):raise RuntimeError('Explicit developer review declined model proposal')
        self.click('approve');z=self.wait(lambda x:x['proposal'] is None and bool(x['pending']),'Panel authorization not accepted')
        self.actions.append({'kind':'explicit_panel_review_approval','actualStartedNs':t,'actualCompletedNs':now(),'elapsedMs':ms(now()-t),'proposal':p,'review':'developer-proxy review against visible goal; not physical user timing'})
    def edit(self,step=False):
        n=len(self.s.edits);t=now();self.click('step' if step else 'run')
        z=self.wait(lambda x:len(self.s.edits)>n and not x['running'] and not x['checking'] and not x['inflight'],'Actual action did not settle',35)
        self.actions.append({'kind':'panel_step' if step else 'panel_run','actualStartedNs':t,'elapsedMs':ms(now()-t),'newEdits':len(self.s.edits)-n});self.screen('settled-'+str(len(self.s.edits)))
        return self.s.edits[n:]
    def revise(self,new_goal,keep,ask):
        t=now();s=self.s.snapshot();self.field('goal',new_goal)
        for x in s['pending']:
            sel=self.p.locator('#pending input[data-ticket-id="'+x['id']+'"]')
            sel.set_checked(bool(keep(x['operation'])))
        self.p.locator('#run-retained').set_checked(True);self.p.locator('#ask-on-revise').set_checked(ask)
        self.screen('revision-review');self.click('revise')
        z=self.wait(lambda x:x['version']>s['version'],'Revision did not apply')
        self.actions.append({'kind':'actual_user_proxy_revision','actualStartedNs':t,'actualCompletedNs':now(),'elapsedMs':ms(now()-t),'version':z['version'],'priorPending':s['pending'],'retained':[x['operation'] for x in s['pending'] if keep(x['operation'])]});return z
    def export(self):
        t=now()
        with self.p.expect_download(timeout=28000) as d:self.click('export')
        dl=d.value;name='panel-download'+('.drawio' if self.s.app_name=='drawio' else '.png');p=self.out/name;dl.save_as(str(p));exp=self.s.snapshot()['latestExport'];assert sha(p)==exp['sha256']
        self.actions.append({'kind':'actual_panel_native_export','actualNs':now(),'elapsedMs':ms(now()-t),'file':name,'sha256':sha(p),'bytes':p.stat().st_size,'verifiedNativeUiDownload':True})
        self.screen('native-exporting');return p
    def close(self):
        try:
            self.screen('final-panel');self.click('close');self.wait(lambda z:z['closed'],'close delayed',135)
        except Exception:pass
        self.ctx.close();self.panel.close();dump(self.out/'actual-panel-actions.json',self.actions)
def dev(b,out,app):
    raster=app=='jspaint';starter=ROOT/('docs/visual39/dev-fixtures/dev.png' if raster else 'docs/visual39/dev-fixtures/dev.drawio')
    u=UI(b,out,app,starter,'Explicit development test; exact visible anchors, no model.')
    try:
        if raster:
            u.choose('vent','VENT INTAKE',[175,170,229,214],['mark'])
            u.prepare([{'op':'mark','target':'vent','color':'red'}]);u.approve(lambda _:True);r=u.edit(True)[0];print('dev unsafe region',r['ok'],r.get('reason'),r['actualInputEvents'],flush=True);assert not r['ok'] and not r['physical']
            u.choose('vent','VENT INTAKE',[166,163,238,222],['mark'],True)
            u.choose('pressure','PRESSURE',[421,163,493,222],['mark'])
            u.prepare([{'op':'mark','target':'vent','color':'green'},{'op':'mark','target':'pressure','color':'red'}]);u.approve(lambda _:True);rr=u.edit();print('dev paint',[(x['ok'],x.get('reason'),x['actualInputEvents']) for x in rr],flush=True)
            assert len(rr)==2 and all(q['ok'] for q in rr)
        else:
            u.choose('river','River Input',[395,223,544,282],['rename','bold','drag','hold'])
            u.prepare([{'op':'hold','target':'river'}]);u.approve(lambda _:True);r=u.edit(True)[0];print('dev diagram explicit HOLD',r['ok'],r.get('reason'),r['actualInputEvents'],flush=True);assert not r['ok'] and not r['physical']
            u.choose('river','River Input',[395,223,544,282],['rename','bold','drag'],True)
            u.choose('ocean','Ocean Output',[805,223,954,282],['rename','bold'])
            u.prepare([{'op':'rename','target':'river','newLabel':'Water Source'},{'op':'bold','target':'river','bold':True},{'op':'rename','target':'ocean','newLabel':'Output Port'}]);u.approve(lambda _:True);rr=u.edit();print('dev diagram',[(x['ok'],x.get('reason'),x['actualInputEvents']) for x in rr],flush=True);assert len(rr)==3 and all(q['ok'] for q in rr)
        u.export();u.screen('success');print('actual panel export success',app,flush=True)
    finally:u.close()
if __name__=='__main__':
    out=Path(sys.argv[2]);app=sys.argv[1]
    with sync_playwright() as sp:
        b=sp.chromium.launch(channel='msedge',headless=True,args=['--mute-audio','--disable-gpu','--disable-extensions','--disable-background-networking'])
        try:dev(b,out,app)
        finally:b.close()
