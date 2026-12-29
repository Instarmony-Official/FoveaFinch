"""User entry point test of the actual three-arm offline evidence viewer."""
from playwright.sync_api import sync_playwright
from .data02 import ROOT

def main():
    pth=ROOT/"anchor-preview02.html";out=ROOT/"proof/anchor-lab/runs/anchor19formal"
    with sync_playwright() as p:
        b=p.chromium.launch(channel="msedge",headless=True,args=["--mute-audio","--disable-background-networking"])
        try:
            ctx=b.new_context(viewport={"width":1540,"height":960},service_workers="block")
            ctx.route("**/*",lambda r:r.continue_() if r.request.url.startswith("file:") else r.abort())
            pg=ctx.new_page();err=[];pg.on("pageerror",lambda e:err.append(str(e)))
            pg.goto(pth.as_uri(),wait_until="load")
            def ready():
                pg.wait_for_function("['static','old_tracker','new_tracker'].every(k=>document.getElementById(k+'Canvas').dataset.readyFrame===document.getElementById('frame').value)")
            ready()
            assert pg.locator("#loc").inner_text()=="91/110 = 82.7%"
            assert pg.locator("#naturalHold").inner_text()=="26/31"
            assert pg.locator("#revoke").inner_text()=="27/27"
            assert pg.locator("#clip option").count()==24
            pg.locator("#edge").click();ready()
            assert pg.locator("#new_trackerState").inner_text()=="LOCALIZED"
            pg.locator("#fast").click();ready()
            assert pg.locator("#new_trackerState").inner_text()=="LOCALIZED"
            assert "missed" in pg.locator("#old_trackerState").inner_text()
            pg.screenshot(path=str(out/"preview-fast.png"),full_page=True)
            pg.locator("#identityFailure").click();ready()
            assert pg.locator("#new_trackerState").inner_text()=="INCORRECT IDENTITY PROPOSAL"
            assert pg.locator("#old_trackerState").inner_text()=="CORRECT HOLD"
            pg.locator("#truth").uncheck();ready();pg.locator("#truth").check();ready()
            pg.screenshot(path=str(out/"preview-identity-failure.png"),full_page=True)
            pg.locator("#clip").select_option("0");ready()
            pg.locator("#play").click();pg.wait_for_function("Number(document.getElementById('frame').value)>0")
            pg.locator("#play").click()
            assert not err
            ctx.close()
            mobile=b.new_context(viewport={"width":390,"height":844},service_workers="block")
            mobile.route("**/*",lambda r:r.continue_() if r.request.url.startswith("file:") else r.abort())
            mp=mobile.new_page();mp.goto(pth.as_uri(),wait_until="load")
            mp.wait_for_function("document.getElementById('new_trackerCanvas').dataset.readyFrame==='0'")
            assert mp.evaluate("document.documentElement.scrollWidth<=innerWidth")
            mobile.close()
            print("Three-arm preview all 24, true edge and fast recovery examples, exact identity-failure case, truth toggle, playback and narrow layout checked.")
        finally:b.close()
if __name__=="__main__":main()
