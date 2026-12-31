"""Extra development-only genuine current anchored drag/click test."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from foveafinch_visual.ui_rehearsal import UI,ROOT,dump
import sys
def run(b,p):
    u=UI(b,p,'drawio',ROOT/'docs/visual39/dev-fixtures/dev.drawio','Development only: explicitly move selected River Input to approved blank region and inspect.')
    try:
        u.choose('river','River Input',[395,223,544,282],['drag','click'])
        u.choose('blank-destination','Explicit empty destination',[580,380,758,464],['click'])
        u.prepare([{'op':'click','target':'river'},{'op':'drag','target':'river','destination':'blank-destination'}]);u.approve(lambda _:True)
        rr=u.edit();print('actual clickable/drag results',[(r['operation'],r['ok'],r.get('reason'),r.get('requestedNewBox'),r['actualInputEvents']) for r in rr],flush=True)
        u.export();dump(p/'drag-smoke-result.json',{'purpose':'separate actual development smoke, not formal','edits':rr,'actualVerifiedCount':sum(r['ok'] for r in rr),'actualAnchorStates':u.s.snapshot()['anchors']})
    finally:u.close()
if __name__=='__main__':
    with sync_playwright() as sp:
        b=sp.chromium.launch(channel='msedge',headless=True,args=['--disable-gpu','--mute-audio','--disable-extensions','--disable-background-networking'])
        try:run(b,Path(sys.argv[1]))
        finally:b.close()
