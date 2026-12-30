"""Run the actual user's local evidence entry, inspect every source/author."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from .event_data01 import ROOT,D
from .run_open_vocab01 import METHODS
def main():
    q=(D/'open-vocab01-results/preview-data.js').read_text('utf8').strip();data=json.loads(q.removeprefix('window.OV26=').removesuffix(';'));assert len(data['frames'])==192
    out=ROOT/'proof/anchor-lab/open-vocab26-preview';out.mkdir(exist_ok=True,parents=True)
    with sync_playwright() as p:
        br=p.chromium.launch(channel='msedge',headless=True,args=['--mute-audio','--disable-background-networking'])
        try:
            ctx=br.new_context(viewport={'width':1440,'height':1080},service_workers='block');ctx.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort());pg=ctx.new_page();errors=[];pg.on('pageerror',lambda e:errors.append(str(e)));pg.goto((ROOT/'open-vocab-preview01.html').as_uri(),wait_until='load')
            def ready():pg.wait_for_function("""['prior_event_head','omdet_open_vocab'].every(k=>document.getElementById(k+'Canvas').dataset.ready===[document.getElementById('frame').value,document.getElementById('author').value,document.getElementById('raw').checked,document.getElementById('truth').checked].join('-'))""")
            ready();assert pg.locator('#frame option').count()==192
            for title,i in data['examples'].items():
                pg.locator('[data-example="'+title+'"]').click();ready();assert int(pg.locator('#frame').input_value())==i;pg.screenshot(path=str(out/f'{title}.png'),full_page=True)
            for a in (0,1):
                pg.locator('#author').select_option(str(a))
                for i,r in enumerate(data['frames']):
                    pg.locator('#frame').select_option(str(i));ready();assert pg.locator('#frameLabel').inner_text().startswith(r['id'])
                    for k in METHODS:
                        z=r['arms'][k]['authors'][a];state='MISSING ACTUAL SOURCE' if not r['path'] else 'WRONG STATIC CLASS PROPOSAL' if z['wrongSelected'] else 'ALL REQUIRED INSTANCES' if z['complete'] else 'MISS / PARTIAL' if z['required'] else 'HOLD' if z['correctHold'] else 'STATIC PROPOSAL'
                        assert pg.locator('#'+k+'State').inner_text()==state
            pg.locator('#raw').uncheck();ready();pg.locator('#truth').uncheck();ready();pg.locator('#raw').check();ready();pg.locator('#truth').check();ready();assert not errors,errors;ctx.close()
            c=br.new_context(viewport={'width':390,'height':844},service_workers='block');c.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort());m=c.new_page();m.goto((ROOT/'open-vocab-preview01.html').as_uri(),wait_until='load');m.wait_for_function("document.getElementById('omdet_open_vocabCanvas').dataset.ready==='0-0-true-true'");assert m.evaluate('document.documentElement.scrollWidth<=innerWidth');c.close()
        finally:br.close()
    print('Verified actual offline Edge viewer: 192 planned current checkpoints x two independent authors x both actual model arms, missing-source view, controls, mobile; no network or native game input.')
if __name__=='__main__':main()
