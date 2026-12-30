"""Test actual local runtime dashboard with real data and interaction."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from .event_data01 import ROOT,D
def main():
    s=(D/'runtime27-results/preview-data.js').read_text('utf8').strip();d=json.loads(s.removeprefix('window.RUNTIME27=').removesuffix(';'));assert len(d['rows'])==208 and len(d['resources'])==85
    out=ROOT/'proof/anchor-lab/runtime27-viewer';out.mkdir(exist_ok=True,parents=True)
    with sync_playwright() as p:
        br=p.chromium.launch(channel='msedge',headless=True,args=['--mute-audio','--disable-background-networking'])
        try:
            c=br.new_context(viewport={'width':1440,'height':1080},service_workers='block');c.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort());g=c.new_page();err=[];g.on('pageerror',lambda x:err.append(str(x)));g.goto((ROOT/'runtime27-preview.html').as_uri(),wait_until='load');g.wait_for_function("document.querySelectorAll('#chart circle').length===208")
            assert 'No runtime candidate qualified' in g.locator('#verdict').inner_text()
            assert g.locator('#row option').count()==208
            g.screenshot(path=str(out/'full.png'),full_page=True)
            for arm,number in [('baseline',64),('interleaved',144),('official',112),('cached_cpu',48),('cached_cpu_tf32',48),('all',208)]:
                g.locator('#filter').select_option(arm);g.wait_for_function(f"document.querySelectorAll('#chart circle').length==={number}");assert g.locator('#row option').count()==number
            for i in [0,63,64,207]:
                g.locator('#row').select_option(str(i));assert g.locator('#breakdown').get_attribute('data-row')==str(i)
                assert d['rows'][i]['id'] in g.locator('#detailMeta').inner_text()
            assert not err,err;c.close()
            m=br.new_context(viewport={'width':390,'height':844},service_workers='block');m.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort());pg=m.new_page();pg.goto((ROOT/'runtime27-preview.html').as_uri(),wait_until='load');pg.wait_for_function("document.querySelectorAll('#chart circle').length===208");assert pg.evaluate('document.documentElement.scrollWidth<=innerWidth');pg.screenshot(path=str(out/'mobile.png'),full_page=True);m.close()
        finally:br.close()
    print('Actual offline Edge runtime dashboard verified: all208 measured baseline/paired rows, filters and timing interaction, 85 resource samples, responsive mobile; no network.')
if __name__=='__main__':main()
