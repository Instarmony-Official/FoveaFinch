"""Test user's actual local viewer with real scored source; no network."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from .event_data01 import ROOT,D
from .event_runtime01 import METHODS
def main():
    raw=(D/'event-vision01-results/preview-data.js').read_text('utf8').strip()
    data=json.loads(raw.removeprefix('window.EVENT25=').removesuffix(';'));page=ROOT/'event-preview01.html';out=ROOT/'proof/anchor-lab/event25-preview';out.mkdir(exist_ok=True,parents=True)
    assert len(data['rows'])==336
    with sync_playwright() as p:
        browser=p.chromium.launch(channel='msedge',headless=True,args=['--mute-audio','--disable-background-networking'])
        try:
            context=browser.new_context(viewport={'width':1440,'height':1120},service_workers='block');context.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort());pg=context.new_page();errors=[];pg.on('pageerror',lambda e:errors.append(str(e)));pg.goto(page.as_uri(),wait_until='load')
            def ready():pg.wait_for_function("""['sync_full','sync_event','async_event'].every(k=>document.getElementById(k+'Canvas').dataset.ready===document.getElementById('frame').value+'-'+document.getElementById('author').value)""")
            ready();assert pg.locator('#frame option').count()==336
            for key,i in data['examples'].items():
                pg.locator('[data-example="'+key+'"]').click();ready();assert int(pg.locator('#frame').input_value())==i;pg.screenshot(path=str(out/f'{key}.png'),full_page=True)
            # Exercise all 336 source checkpoints and both independent author
            # scoring labels through the actual interactive local user entry.
            for a in (0,1):
                pg.locator('#author').select_option(str(a))
                for i,r in enumerate(data['rows']):
                    pg.locator('#frame').select_option(str(i));ready();assert pg.locator('#frameLabel').inner_text().startswith(r['id'])
                    for k in METHODS:
                        q=r['arms'][k]['authors'][a];wrong=any(not z['correct'] for z in q['checks']);expected='WRONG VIRTUAL' if wrong else 'ALL REQUIRED COVERED' if q['allRequired'] else 'MISS / PARTIAL' if q['requiredEventIds'] else 'HOLD' if q['correctHold'] else 'CANDIDATE'
                        assert pg.locator('#'+k+'State').inner_text()==expected
            assert not errors,errors;context.close()
            m=browser.new_context(viewport={'width':390,'height':844},service_workers='block');m.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort());mp=m.new_page();mp.goto(page.as_uri(),wait_until='load');mp.wait_for_function("document.getElementById('async_eventCanvas').dataset.ready==='0-0'");assert mp.evaluate('document.documentElement.scrollWidth<=innerWidth');mp.screenshot(path=str(out/'mobile.png'),full_page=True);m.close()
        finally:browser.close()
    print('Actual entrypoint validated: 336 checkpoints x two independent labels x three true replay arms; canvas source, verdicts, examples and responsive mobile. 0 gameplay inputs or network.')
if __name__=='__main__':main()
