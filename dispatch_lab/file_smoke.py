"""Verify the no-backend user entry point and actual export in a private browser."""

import json
from playwright.sync_api import sync_playwright
from .browser_eval import ROOT, OUT, open_browser, context, wait, save


def main():
    with sync_playwright() as pw:
        b = open_browser(pw)
        ctx = context(b)
        p = ctx.new_page()
        p.goto((ROOT / "dispatch_lab/index.html").as_uri())
        wait(p, "typeof dispatchState==='function' && dispatchState().ready", 8000)
        p.locator("#confirm").click()
        wait(p, "dispatchState().everArmed")
        wait(p, "!dispatchState().active", 10000)
        r = p.evaluate("dispatchReport()")
        assert (
            r["status"] == "Mission complete"
            and len(r["world"]["shots"]) == 3
            and all(s["physical"] for s in r["world"]["shots"])
        )
        with p.expect_download() as download:
            p.locator("#export").click()
        download.value.save_as(OUT / "dispatch-file-export.json")
        d = json.loads((OUT / "dispatch-file-export.json").read_text(encoding="utf8"))
        assert r["world"]["shots"] == d["world"]["shots"]
        save("dispatch-file-smoke.json", r)
        p.screenshot(path=OUT / "dispatch-file-final.png")
        print("PASS direct-file mission and export", flush=True)
        ctx.close()
        b.close()


if __name__ == "__main__":
    main()
