"""Actual separate panel cancellation: after first edit, revoke queued second."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from foveafinch_visual.ui_rehearsal import UI,ROOT,dump
import sys
def run(b,p):
    u=UI(b,p,'drawio',ROOT/'docs/visual39/dev-fixtures/dev.drawio','Development only: rename this card, then cancel before approved bold.')
    try:
        u.choose('river','River Input',[395,223,544,282],['rename','bold'])
        u.prepare([{'op':'rename','target':'river','newLabel':'Water Source'},{'op':'bold','target':'river','bold':True}]);u.approve(lambda _:True)
        r=u.edit(True);assert len(r)==1 and r[0]['ok']
        prior=u.s.snapshot()['pending'];assert len(prior)==1
        u.click('cancel');z=u.wait(lambda x:x['cancelled'] and not x['pending'],'actual panel cancellation not settled')
        u.p.wait_for_timeout(500);assert len(u.s.edits)==1 and all(t['status']=='revoked' for t in z['recentTickets'] if t['id']==prior[0]['id'])
        u.screen('actual-cancelled-panel');u.export()
        dump(p/'cancel-smoke-result.json',{'purpose':'separate offline actual panel cancellation','actualNativeMutations':len(u.s.edits),'actualQueuedRevoked':prior[0]['id'],'noSecondMutation':True,'actualCancelVersion':z['version'],'actualModelCalls':0})
        print('actual panel cancellation: first mutation verified, second revoked before native input',flush=True)
    finally:u.close()
if __name__=='__main__':
    with sync_playwright() as sp:
        b=sp.chromium.launch(channel='msedge',headless=True,args=['--disable-gpu','--mute-audio','--disable-extensions','--disable-background-networking'])
        try:run(b,Path(sys.argv[1]))
        finally:b.close()
