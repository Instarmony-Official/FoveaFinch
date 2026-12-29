"""Pre-registered native-game development admission, not formal evidence."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from .calibrate import open_browser,ROOT
from .cases import DEV
from .episode import play
def run_api(rt,label):
    out=ROOT/"proof/skydive-development"/label
    out.mkdir(exist_ok=False,parents=True)
    with sync_playwright() as p:
        browser=open_browser(p)
        try:
            for n,c in enumerate(DEV[:1] if label=="dev02" else DEV):
                play(rt,browser,c,"persistent",out/f"dev-{n+1:02}",cap_calls=2,cap_seconds=(180 if label=="dev02" else 60))
        finally:browser.close()
