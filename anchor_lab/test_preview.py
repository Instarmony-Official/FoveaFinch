"""Test actual user-opened offline evidence page in isolated headless Edge."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from . import data

def main():
    page_file=data.ROOT/"anchor-preview.html"
    screenshot=data.ROOT/"proof/anchor-lab/runs/anchor18formal/preview-check.png"
    with sync_playwright() as p:
        b=p.chromium.launch(channel="msedge",headless=True,args=["--mute-audio","--disable-background-networking"])
        try:
            c=b.new_context(viewport={"width":1440,"height":960},service_workers="block")
            c.route("**/*",lambda r:r.continue_() if r.request.url.startswith("file:") else r.abort())
            pg=c.new_page();errors=[];pg.on("pageerror",lambda e:errors.append(str(e)))
            pg.goto(page_file.as_uri(),wait_until="load")
            pg.wait_for_function("document.getElementById('trackerCanvas').dataset.readyFrame==='0'")
            assert pg.locator("#localization").inner_text()=="70/90"
            assert pg.locator("#holds").inner_text()=="54/54"
            assert pg.locator("#admission").inner_text()=="Admission not passed"
            assert pg.locator("#clip option").count()==24
            def select(i,frame):
                pg.locator("#clip").select_option(str(i))
                pg.locator("#frame").fill(str(frame))
                pg.wait_for_function("i=>document.getElementById('trackerCanvas').dataset.readyFrame===String(i) && document.getElementById('staticCanvas').dataset.readyFrame===String(i)",arg=frame)
            select(6,3)
            assert "visible target missed" in pg.locator("#trackerState").inner_text()
            select(1,3)
            assert "authorization withdrawn" in pg.locator("#timestamp").inner_text()
            assert pg.locator("#trackerState").inner_text()=="CORRECT HOLD"
            assert pg.locator("#staticState").inner_text()=="CORRECT HOLD"
            select(19,6)
            assert pg.locator("#trackerState").inner_text()=="LOCALIZED"
            pg.locator("#truth").uncheck()
            pg.wait_for_function("document.getElementById('trackerCanvas').dataset.readyFrame==='6'")
            pg.locator("#truth").check()
            pg.wait_for_function("document.getElementById('trackerCanvas').dataset.readyFrame==='6'")
            pg.screenshot(path=str(screenshot),full_page=True)
            pg.locator("#play").click()
            pg.wait_for_function("Number(document.getElementById('frame').value)>0 && Number(document.getElementById('frame').value)<6")
            pg.locator("#play").click()
            assert not errors,errors
            c.close()
            mobile=b.new_context(viewport={"width":390,"height":844},service_workers="block")
            mobile.route("**/*",lambda r:r.continue_() if r.request.url.startswith("file:") else r.abort())
            mp=mobile.new_page();mp.goto(page_file.as_uri(),wait_until="load")
            mp.wait_for_function("document.getElementById('trackerCanvas').dataset.readyFrame==='0'")
            assert mp.evaluate("document.documentElement.scrollWidth<=innerWidth")
            assert mp.locator("#localization").inner_text()=="70/90"
            mobile.close()
            print("Offline preview: all 24 clips, same-frame canvas, disclosed miss, actual revoke, correct tracked case, truth toggle, playback, narrow 390px overflow check verified.")
        finally:b.close()

if __name__=="__main__":main()
