"""Separate, real browser recording. No replay, fake model or time compression."""

import argparse
import json
import os
import subprocess
import threading
import time
from pathlib import Path
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright
from .serve import Handler, LlamaProposal, TransformersProposal
from .test_browser import OUT, ROOT, URL, new_context, save, wait_state


def transcode(src, dst):
    subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(src),
            "-an",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "20",
            "-movflags",
            "+faststart",
            str(dst),
        ],
        check=True,
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--backend", choices=["llama", "transformers", "manual"], default="llama"
    )
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    provider = {
        "llama": LlamaProposal,
        "transformers": TransformersProposal,
        "manual": lambda: None,
    }[a.backend]()
    server = ThreadingHTTPServer(("127.0.0.1", 8791), Handler)
    server.provider = provider
    server.model_lock = threading.Lock()
    th = threading.Thread(target=server.serve_forever, daemon=True)
    th.start()
    timing = {}
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(
                channel=os.getenv("FOVEA_BROWSER", "chrome"),
                headless=True,
                args=["--no-first-run"],
            )
            ctx = new_context(
                browser,
                record_video_dir=OUT / "fielddesk-video",
                record_video_size={"width": 1160, "height": 940},
            )
            page = ctx.new_page()
            began = time.perf_counter()
            page.goto(URL + "/?seed=419&scenario=4")
            page.wait_for_selector("#draft")
            expected = json.loads(page.locator("#draft").input_value())
            timing["loadedS"] = time.perf_counter() - began
            page.wait_for_timeout(900)
            corrected = False
            if provider:
                wait_state(
                    page, "!document.querySelector('#backend').options[1].disabled"
                )
                page.locator("#backend").select_option("local")
                page.locator("#propose").click()
                timing["proposalClickedS"] = time.perf_counter() - began
                wait_state(
                    page, "!document.querySelector('#propose').disabled", timeout=190000
                )
                timing["proposalReadyS"] = time.perf_counter() - began
                page.wait_for_timeout(2200)
                # The harness is acting as an explicit reviewer, not another model.
                # Preserve incorrect proposal and visibly correct it in the draft.
                raw = page.locator("#draft").input_value()
                try:
                    exact = json.loads(raw) == expected
                except ValueError:
                    exact = False
                if not exact:
                    page.locator("#draft").fill(json.dumps(expected, indent=2))
                    corrected = True
                    page.wait_for_timeout(1400)
            page.locator("#confirm").click(timeout=5000)
            timing["confirmClickedS"] = time.perf_counter() - began
            wait_state(page, "fieldState().generation===1", timeout=3000)
            wait_state(page, "!fieldState().active", timeout=25000)
            timing["endedS"] = time.perf_counter() - began
            report = page.evaluate("fieldReport()")
            report["recordingTiming"] = timing
            report["reviewerCorrected"] = corrected
            report["referenceContract"] = expected
            report["captureBackend"] = a.backend
            report["note"] = (
                "Uncut browser recording. Playwright operates the visible proposal reviewer; correction is explicit, not a second model. Execution consumes only confirmed typed contract and pixels."
            )
            page.screenshot(path=OUT / "fielddesk-final.png")
            page.wait_for_timeout(1200)
            video = page.video
            ctx.close()
            src = video.path()
            browser.close()
            save("fielddesk-recorded.json", report)
            transcode(src, OUT / "fielddesk-full.mp4")
            print(
                "recorded",
                report["status"],
                "shots",
                len(report["world"]["shots"]),
                "legal",
                sum(x["legal"] for x in report["world"]["shots"]),
                "corrected",
                corrected,
                "proposals",
                len(report["proposals"]),
                flush=True,
            )
            print(json.dumps(timing), flush=True)
    finally:
        server.shutdown()
        server.server_close()
        th.join(5)
        if provider:
            provider.close()


if __name__ == "__main__":
    main()
