"""Exercise the actual UI in a private headless Chromium instance; never attaches to a user's browser."""

from pathlib import Path
import json, os, shutil, statistics, sys, time
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "proof"
OUT.mkdir(exist_ok=True)
URL = os.getenv("FOVEA_URL", "http://127.0.0.1:8786")


def save(f, x):
    (OUT / f).write_text(json.dumps(x, ensure_ascii=False, indent=2), encoding="utf8")


def stats(vals):
    s = sorted(vals)
    return (
        {
            k: round(s[round((len(s) - 1) * p)], 2)
            for k, p in [("p50", 0.5), ("p95", 0.95)]
        }
        if s
        else {}
    )


def main():
    with sync_playwright() as pw:
        channel = os.getenv("FOVEA_BROWSER", "chrome")
        browser = pw.chromium.launch(
            channel=channel,
            headless=True,
            args=["--no-first-run", "--disable-background-timer-throttling"],
        )
        ctx = browser.new_context(
            viewport={"width": 1200, "height": 930},
            device_scale_factor=1,
            accept_downloads=True,
        )
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto(URL)
        page.wait_for_selector("#arena")
        page.wait_for_function(
            "document.querySelector('#backend').value==='model'", timeout=5000
        )
        page.locator("#start").click()
        page.wait_for_function("finchReport().marks.length===1", timeout=160000)
        page.wait_for_function("finchReport().shots.length>0", timeout=16000)
        page.screenshot(path=OUT / "phase1.png")
        page.wait_for_function("finchReport().marks.length===2", timeout=50000)
        page.wait_for_function(
            "finchReport().shots.some(s=>s.rev===finchReport().marks.at(-1).version)",
            timeout=16000,
        )
        page.screenshot(path=OUT / "phase2.png")
        page.wait_for_function("finchReport().status==='双阶段演示完成'", timeout=18000)
        page.screenshot(path=OUT / "field-desk.png")
        run = page.evaluate("finchReport()")
        save("live-run.json", run)
        assert [m["color"] for m in run["marks"]] == ["coral", "teal"], run["marks"]
        targets = {m["version"]: m["color"] for m in run["marks"]}
        assert all(
            s["color"] == targets[s["rev"]] and s["lit"] for s in run["shots"]
        ), run["shots"]
        with page.expect_download() as dl:
            page.locator("#save").click()
        dl.value.save_as(OUT / "field-card.png")
        page.locator("#goal").fill("暂停拍摄")
        page.locator("#apply").click()
        page.wait_for_function("finchReport().marks.length===1")
        assert page.evaluate("finchReport().marks[0].color===null")
        page.locator("[data-goal^='改主意']").click()
        page.wait_for_function("finchReport().marks.length===2")
        page.keyboard.press("Escape")
        time.sleep(0.2)
        assert not page.evaluate("finchReport().active")
        assert not errors, errors
        print("E2E PASS", len(run["shots"]), "shots", flush=True)
        ctx.close()
        browser.close()


if __name__ == "__main__":
    main()
