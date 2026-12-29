"""Original local practice UI-only calibration; never inspect page code or state."""
from pathlib import Path
import time
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
UI=ROOT/".tools/skydive-v2/index.html"
OUT=ROOT/"proof/skydive-calibration"
def open_browser(p):
    return p.chromium.launch(channel="msedge",headless=True,args=["--mute-audio","--disable-background-networking"])
def make_page(browser,record=None):
    kwargs={"viewport":{"width":1280,"height":900},"device_scale_factor":1,"service_workers":"block"}
    if record is not None:
        kwargs.update(record_video_dir=str(record),record_video_size={"width":1280,"height":900})
    context=browser.new_context(**kwargs)
    context.route("**/*",lambda route:route.continue_() if route.request.url.startswith(UI.parent.as_uri()+"/") else route.abort())
    page=context.new_page()
    page.goto(UI.as_uri(), wait_until="load")
    return context,page
def navigate(page,screen,x,y):
    page.wait_for_timeout(500)
    page.mouse.wheel(0,2100)
    page.wait_for_timeout(500)
    for _ in range(screen-1):
        page.mouse.wheel(0,690)
        page.wait_for_timeout(450)
    page.mouse.click(x,y)
def main():
    OUT.mkdir(exist_ok=True,parents=True)
    with sync_playwright() as p:
        browser=open_browser(p)
        for name,screen,x,y in [("mole",1,143,405),("tennis",2,650,425)]:
            c,page=make_page(browser)
            navigate(page,screen,x,y)
            page.wait_for_timeout(150)
            page.screenshot(path=str(OUT/f"{name}-rule.png"))
            page.wait_for_timeout(3150)
            for i in range(4):
                page.screenshot(path=str(OUT/f"{name}-active{i}.png"))
                page.wait_for_timeout(650)
            c.close()
        browser.close()
if __name__=="__main__": main()
