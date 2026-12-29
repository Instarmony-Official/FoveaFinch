"""Record the live application and its local model, as silent MP4. No reconstruction or synthetic timeline."""

from pathlib import Path
import os, subprocess, time, json
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "proof"
URL = os.getenv("FOVEA_URL", "http://127.0.0.1:8786")
with sync_playwright() as pw:
    br = pw.chromium.launch(channel=os.getenv("FOVEA_BROWSER", "chrome"), headless=True)
    ctx = br.new_context(
        viewport={"width": 1080, "height": 960},
        record_video_dir=OUT / "video-scratch",
        record_video_size={"width": 1080, "height": 960},
    )
    page = ctx.new_page()
    page.goto(URL)
    page.wait_for_function("document.querySelector('#backend').value==='model'")
    page.locator("#start").click()
    page.wait_for_function("finchReport().status==='双阶段演示完成'", timeout=150000)
    report = page.evaluate("finchReport()")
    if len(report["marks"]) < 2 or not all(
        any(
            s["rev"] == m["version"] and s["lit"] and s["color"] == m["color"]
            for s in report["shots"]
        )
        for m in report["marks"]
    ):
        raise RuntimeError("live result did not demonstrate both stages")
    time.sleep(1)
    video = page.video
    ctx.close()
    src = video.path()
    br.close()
    (OUT / "recorded-run.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8"
    )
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
            "19",
            "-movflags",
            "+faststart",
            str(OUT / "FoveaFinch-demo.mp4"),
        ],
        check=True,
    )
    print(OUT / "FoveaFinch-demo.mp4")
