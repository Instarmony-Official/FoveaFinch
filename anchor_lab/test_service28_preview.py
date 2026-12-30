"""Verify actual user's local service overlap viewer, all run selections."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from .event_data01 import ROOT,D
def main():
    source=(D/'service28-results/preview-data.js').read_text('utf8').strip();data=json.loads(source.removeprefix('window.SERVICE28=').removesuffix(';'));assert len(data['runs'])==24
    out=ROOT/'proof/anchor-lab/service28-viewer';out.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as p:
        b=p.chromium.launch(channel='msedge',headless=True,args=['--mute-audio','--disable-background-networking'])
        try:
            c=b.new_context(viewport={'width':1440,'height':1140},service_workers='block');c.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort());g=c.new_page();err=[];g.on('pageerror',lambda e:err.append(str(e)));g.goto((ROOT/'service28-preview.html').as_uri(),wait_until='load')
            def ready(i):g.wait_for_function(f"document.getElementById('roiCanvas').dataset.ready==='{i}' && document.getElementById('semanticCanvas').dataset.ready==='{i}'")
            for i,r in enumerate(data['runs']):
                g.locator('#run').select_option(str(i));ready(i);assert g.locator('#timelineTitle').inner_text().startswith(r['id'])
            idx=next((i for i,r in enumerate(data['runs']) if r['example']),0);g.locator('#run').select_option(str(idx));ready(idx);g.screenshot(path=str(out/'actual-overlap.png'),full_page=True);assert not err,err;c.close()
            c=b.new_context(viewport={'width':390,'height':844},service_workers='block');c.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort());m=c.new_page();m.goto((ROOT/'service28-preview.html').as_uri(),wait_until='load');m.wait_for_function("document.getElementById('roiCanvas').dataset.ready==='0'");assert m.evaluate('document.documentElement.scrollWidth<=innerWidth');c.close()
        finally:b.close()
    print('Actual local Edge service dashboard tested all24 planned run selections, actual overlap sources, timeline and responsive mobile; no network or native input.')
if __name__=='__main__':main()
