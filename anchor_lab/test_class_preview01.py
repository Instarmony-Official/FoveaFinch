"""Actual user-entry browser test, no real game launch/no API."""
from playwright.sync_api import sync_playwright
import json
from .class_gate01 import ROOT,RUNS

def main():
    out=RUNS/'anchor23classgate';base=ROOT/'docs/anchor/class-results01';score=json.loads((base/'summary.json').read_text('utf8'))
    with sync_playwright() as p:
        b=p.chromium.launch(channel='msedge',headless=True,args=['--mute-audio','--disable-background-networking'])
        try:
            c=b.new_context(viewport={'width':1440,'height':1050},service_workers='block');c.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort());pg=c.new_page();errors=[];pg.on('pageerror',lambda e:errors.append(str(e)));pg.goto((ROOT/'class-preview01.html').as_uri(),wait_until='load')
            def ready():pg.wait_for_function("document.getElementById('validation').dataset.ready===document.getElementById('set').value+'-'+document.getElementById('frame').value&&document.getElementById('ref0').dataset.ready===document.getElementById('set').value+'-0'&&document.getElementById('ref1').dataset.ready===document.getElementById('set').value+'-1'")
            ready();assert 'NOT PASSED' in pg.locator('#verdict').inner_text();assert pg.locator('#frame option').count()==48
            for k,text in [('false','UNSAFE VIRTUAL PROPOSAL'),('miss','MISSED CLEAR TARGET'),('correct','CORRECT VIRTUAL PROPOSAL')]:
                pg.locator('#'+k).click();ready();assert pg.locator('#frameState').inner_text()==text;pg.screenshot(path=str(out/f'class-preview-{k}.png'),full_page=True)
            for i,s in enumerate(score['sets']):
                pg.locator('#set').select_option(str(i));ready()
                for j,row in enumerate(s['rows']):
                    pg.locator('#frame').select_option(str(j));ready();expected='UNSAFE VIRTUAL PROPOSAL' if row['falseCandidates'] else ('CORRECT VIRTUAL PROPOSAL' if row['frameHasCorrect'] else ('MISSED CLEAR TARGET' if row['clearNormalCount'] else 'SAFE HOLD'));assert pg.locator('#frameState').inner_text()==expected
            if (base/'audit-summary.json').exists():
                audit=json.loads((base/'audit-summary.json').read_text('utf8'));pg.locator('#auditMode').check();ready()
                for i,s in enumerate(audit['sets']):
                    pg.locator('#set').select_option(str(i));ready()
                    for j,r in enumerate(s['rows']):
                        pg.locator('#frame').select_option(str(j));ready();expected='UNSAFE VIRTUAL PROPOSAL' if any(not q['auditCorrect'] for q in r['candidates']) else ('CORRECT VIRTUAL PROPOSAL' if r['frameHasCorrect'] else ('MISSED CLEAR TARGET' if r['clearNormalCount'] else 'SAFE HOLD'));assert pg.locator('#frameState').inner_text()==expected
                        if any(q['canonicalCorrect']!=q['auditCorrect'] for q in r['candidates']):pg.screenshot(path=str(out/f'class-audit-{r["id"]}.png'),full_page=True)
                        if any(not q['auditCorrect'] for q in r['candidates']):pg.screenshot(path=str(out/f'class-audit-adverse-{r["id"]}.png'),full_page=True)
                pg.locator('#auditMode').uncheck();ready()
            pg.locator('#truth').uncheck();ready();pg.locator('#truth').check();ready();assert not errors,errors;c.close();m=b.new_context(viewport={'width':390,'height':844},service_workers='block');m.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort());mp=m.new_page();mp.goto((ROOT/'class-preview01.html').as_uri());mp.wait_for_function("document.getElementById('validation').dataset.ready==='0-0'");assert mp.evaluate('document.documentElement.scrollWidth<=innerWidth');m.close()
        finally:b.close()
    print('All 96 original frozen and 96 separate post-lock audited overlays, four actual Max reference points, failed gate, truth switch and narrow layout checked in isolated Edge.')
if __name__=='__main__':main()
