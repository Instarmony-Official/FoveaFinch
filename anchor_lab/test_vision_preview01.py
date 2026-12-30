"""Test actual offline user's four-arm viewer through isolated local Edge."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from .vision_data01 import ROOT,DOC
from .vision_heads01 import METHODS

def main():
    b=DOC/'vision-feature01-results';s=json.loads((b/'summary.json').read_text('utf8'));d=json.loads((b/'preview-data.js').read_text('utf8').removeprefix('window.VISION24_DATA=').strip().removesuffix(';'));page=ROOT/'vision-preview01.html';out=ROOT/'proof/anchor-lab/vision24-preview';out.mkdir(exist_ok=True)
    with sync_playwright() as p:
        br=p.chromium.launch(channel='msedge',headless=True,args=['--mute-audio','--disable-background-networking'])
        try:
            c=br.new_context(viewport={'width':1440,'height':1160},service_workers='block');c.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort());pg=c.new_page();errors=[];pg.on('pageerror',lambda e:errors.append(str(e)));pg.goto(page.as_uri(),wait_until='load')
            def ready():pg.wait_for_function("['raw_template','raw_linear','08b_linear','2b_linear'].every(k=>document.getElementById(k+'Canvas').dataset.ready===document.getElementById('frame').value+'-'+document.getElementById('prior').checked)")
            ready();assert pg.locator('#frame option').count()==32;assert 'not passed in any arm' in pg.locator('#verdict').inner_text();assert pg.locator('#smallGain').is_disabled()
            for key,idx in d['examples'].items():
                pg.locator('#'+key).click();ready();assert int(pg.locator('#frame').input_value())==idx;pg.screenshot(path=str(out/f'{key}.png'),full_page=True)
            for i,r in enumerate(d['frames']):
                pg.locator('#frame').select_option(str(i));ready();assert pg.locator('#frameInfo').inner_text().startswith(r['id'])
                for k in METHODS:
                    a=r['arms'][k];st='WRONG VIRTUAL CANDIDATE' if a['wrongFinal'] else ('TIMELY CORRECT '+str(a['validFinal']) if a['validFinal'] else ('CLASS ACTIVATION WRONG; HELD' if a['rawFalse'] else 'HOLD / MISS'));assert pg.locator('[id="'+k+'State"]').inner_text()==st
            pg.locator('#prior').check();ready();pg.locator('#prior').uncheck();ready();pg.locator('#truth').uncheck();ready();pg.locator('#truth').check();ready();assert not errors,errors;c.close()
            m=br.new_context(viewport={'width':390,'height':844},service_workers='block');m.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort());mp=m.new_page();mp.goto(page.as_uri(),wait_until='load');mp.wait_for_function("document.getElementById('08b_linearCanvas').dataset.ready==='0-false'");assert mp.evaluate('document.documentElement.scrollWidth<=innerWidth');m.close()
        finally:br.close()
    print('User offline viewer validated actual 32 current/previous frames × four shared-candidate arms, all available evidence examples, adjudicated truth toggle, previous RGB and 390px responsive layout.')
if __name__=='__main__':main()
