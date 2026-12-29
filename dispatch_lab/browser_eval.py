"""Actual Chrome execution and negative boundaries. Never substitute a reference for model output."""

import argparse, json, os, subprocess, threading, time
from pathlib import Path
from contextlib import contextmanager
from playwright.sync_api import sync_playwright
from .serve import make_server, Provider
from .freeze import verify
from .schema import normalize

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "proof"
URL = "http://127.0.0.1:8793"


def save(name, obj):
    (OUT / name).write_text(
        json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf8"
    )


def wait(page, expression, timeout=5000):
    deadline = time.monotonic() + timeout / 1000
    while time.monotonic() < deadline:
        if page.evaluate(expression):
            return
        page.wait_for_timeout(50)
    raise TimeoutError(expression)


@contextmanager
def local(provider):
    s = make_server(provider=provider)
    thread = threading.Thread(target=s.serve_forever, daemon=True)
    thread.start()
    try:
        yield
    finally:
        s.shutdown()
        s.server_close()
        thread.join(5)


def open_browser(pw):
    return pw.chromium.launch(
        channel=os.getenv("FOVEA_BROWSER", "chrome"),
        headless=True,
        args=[
            "--no-first-run",
            "--disable-background-timer-throttling",
            "--disable-renderer-backgrounding",
            "--disable-backgrounding-occluded-windows",
        ],
    )


def context(b, video=False):
    kw = {"viewport": {"width": 1320, "height": 900}, "device_scale_factor": 1}
    if video:
        kw.update(
            record_video_dir=OUT / "dispatch-video",
            record_video_size={"width": 1320, "height": 900},
        )
    return b.new_context(**kw)


def transcode(source, target):
    subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(source),
            "-an",
            "-threads",
            "2",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "21",
            "-movflags",
            "+faststart",
            str(target),
        ],
        check=True,
    )


def run(b, case, c, mode, kind, video=False, provider=None):
    ctx = context(b, video)
    p = ctx.new_page()
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    started = time.perf_counter()
    p.goto(
        URL
        + (
            "/?case="
            + case["id"]
            + "&source="
            + ("pipeline" if kind == "pipeline" else "reference")
            if case
            else "/"
        )
    )
    wait(p, "typeof dispatchState === 'function' && dispatchState().ready", 8000)
    if mode == "direct":
        wait(p, "!document.querySelector('#mode').options[1].disabled", 4000)
        p.locator("#mode").select_option("direct")
    if case:
        p.locator("#goal").fill(case["instruction"])
        p.locator("#draft").fill(
            json.dumps(
                c if c is not None else {"decision": "invalid"},
                ensure_ascii=False,
                indent=2,
            )
        )
    if video:
        p.wait_for_timeout(1000)
    if c is None or c.get("decision") != "execute":
        assert p.locator("#confirm").is_disabled()
        status = "Model proposal not executable"
        p.wait_for_timeout(450)
    else:
        p.locator("#confirm").click(timeout=5000)
        try:
            wait(p, "dispatchState().everArmed", 3000)
            wait(p, "!dispatchState().active", 305000)
        except Exception as e:
            errors.append(str(e))
        status = p.evaluate("dispatchState().status")
    data = p.evaluate("dispatchReport()")
    data.update(
        testKind=kind,
        requestedMode=mode,
        caseId=case["id"] if case else "example",
        errors=errors,
        trialWallMs=round((time.perf_counter() - started) * 1000, 2),
        status=status,
        video=video,
    )
    if video:
        p.screenshot(path=OUT / f"dispatch-{data['caseId']}-{mode}-final.png")
        p.wait_for_timeout(850)
        vid = p.video
    ctx.close()
    if video:
        transcode(vid.path(), OUT / f"dispatch-{data['caseId']}-{mode}-full.mp4")
    return data


def warm_data():
    # Independent fictional warm-up, not a held-out board.
    cards = [
        {
            "id": x,
            "category": ("leaf", "star", "water")[i % 3],
            "cost": 1 + i % 3,
            "value": 2 + i,
            "status": "A",
        }
        for i, x in enumerate("ABCDEFGH")
    ]
    return dict(
        contract={
            "decision": "execute",
            "count": 2,
            "reserve": 1,
            "categories": ["leaf", "star", "water"],
            "required": ["A"],
            "before": [],
            "objective": "min_energy",
        },
        visible={"safe": True, "ready": True, "energy": 9, "value": 0, "cards": cards},
        past=[],
        requestId="warm-up",
        timeoutSeconds=165,
    )


def wait_provider(provider, deadline):
    while provider.lock.locked() and time.monotonic() < deadline:
        time.sleep(0.2)
    if provider.lock.locked():
        # Only the owned temporary runtime is terminated, never an unrelated app.
        provider.close()
        end = time.monotonic() + 6
        while provider.lock.locked() and time.monotonic() < end:
            time.sleep(0.1)
        return False
    return True


def main():
    p = argparse.ArgumentParser()
    p.add_argument("suite", choices=["dev", "reference", "compare"])
    a = p.parse_args()
    OUT.mkdir(exist_ok=True)
    f = verify()
    if a.suite == "dev":
        with local(None), sync_playwright() as pw:
            b = open_browser(pw)
            r = run(b, None, {"decision": "execute"}, "sparse", "development")
            save("dispatch-dev.json", r)
            b.close()
            print("developer smoke", r["status"], len(r["world"]["shots"]), flush=True)
        return
    # Test labels are restricted to the separately labelled reference run, never the pipeline input.
    tasks = json.loads((ROOT / "dispatch_lab/holdout.json").read_text(encoding="utf8"))
    if a.suite == "reference":
        rows = []
        with local(None), sync_playwright() as pw:
            b = open_browser(pw)
            for task in tasks:
                c = normalize(task["expected"])[0]
                if c["decision"] != "execute":
                    continue
                row = run(b, task, c, "sparse", "execution-only reference")
                rows.append(row)
                save("dispatch-reference.json", {"rows": rows})
                print(
                    "reference",
                    task["id"],
                    row["status"],
                    len(row["world"]["shots"]),
                    flush=True,
                )
            b.close()
        return
    compiler = json.loads(
        (ROOT / "proof/dispatch-8b-unscored.json").read_text(encoding="utf8")
    )
    actual = {r["id"]: r for r in compiler["rows"]}
    assert len(actual) == 12
    selected = [t for t in tasks if t["id"] in f["comparisonIds"]]
    provider = Provider("direct-steps")
    deadline = time.monotonic() + 1800
    rows = []
    metadata = {
        "selected": f["comparisonIds"],
        "sharedCompile": "one actual compile per case, attributed to both modes",
        "directRuntimeBudgetSeconds": 1800,
        "videoPair": f["comparisonIds"][0],
    }
    try:
        if any(
            actual[t["id"]]["actual"]
            and actual[t["id"]]["actual"]["decision"] == "execute"
            for t in selected
        ):
            try:
                rt = provider.ensure()
                metadata["directInitializationMs"] = rt.init_ms
                metadata["warmup"] = provider.invoke("step", warm_data())
            except Exception as exc:
                provider.dead = True
                provider.close()
                metadata["directInitError"] = type(exc).__name__
        with local(provider), sync_playwright() as pw:
            b = open_browser(pw)
            for i, task in enumerate(selected):
                c = actual[task["id"]]["actual"]
                for mode in (
                    ("sparse", "direct") if i % 2 == 0 else ("direct", "sparse")
                ):
                    before = len(provider.records)
                    if (
                        mode == "direct"
                        and c
                        and c["decision"] == "execute"
                        and (provider.dead or deadline - time.monotonic() < 300)
                    ):
                        row = {
                            "caseId": task["id"],
                            "requestedMode": mode,
                            "status": "Direct runtime budget/unavailable",
                            "testKind": "pipeline",
                            "errors": [],
                            "world": {"shots": [], "events": []},
                            "inputs": [],
                            "past": [],
                            "stepResponses": [],
                            "observations": [],
                            "scans": [],
                            "log": [],
                            "missionStartMs": None,
                            "contract": c,
                            "video": False,
                        }
                    else:
                        row = run(
                            b,
                            task,
                            c,
                            mode,
                            "pipeline",
                            video=(task["id"] == metadata["videoPair"]),
                            provider=provider,
                        )
                    if mode == "direct":
                        wait_provider(provider, deadline)
                        row["serverRequests"] = provider.records[before:]
                    rows.append(row)
                    save("dispatch-browser.json", {"metadata": metadata, "rows": rows})
                    print(
                        task["id"],
                        mode,
                        row["status"],
                        "inputs",
                        len(row["inputs"]),
                        "calls",
                        len(row.get("serverRequests", [])),
                        flush=True,
                    )
            b.close()
    finally:
        provider.close()
        # Store all actual requests, including failed/abandoned outputs, even if a browser stopped.
        save(
            "dispatch-direct-requests.json",
            {"metadata": metadata, "requests": provider.records},
        )


if __name__ == "__main__":
    main()
