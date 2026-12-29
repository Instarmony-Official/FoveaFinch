"""Real wall-clock Chrome trials in an isolated profile; no real desktop automation."""

import argparse, json, os, subprocess, sys, time
from pathlib import Path
from contextlib import contextmanager
from urllib.request import urlopen
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "proof"
URL = "http://127.0.0.1:8791"


def save(name, data):
    (OUT / name).write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8"
    )


@contextmanager
def local_server(backend="manual"):
    import socket

    with socket.socket() as s:
        s.settimeout(0.3)
        if s.connect_ex(("127.0.0.1", 8791)) == 0:
            raise RuntimeError("private test port occupied")
    OUT.mkdir(exist_ok=True)
    with (OUT / "fielddesk-test-server.log").open("w", encoding="utf8") as log:
        proc = subprocess.Popen(
            [sys.executable, "-u", "-m", "fielddesk.serve", "--backend", backend],
            cwd=ROOT,
            stdout=log,
            stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        try:
            deadline = time.monotonic() + 12
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    raise RuntimeError("server exited")
                try:
                    with urlopen(URL + "/health", timeout=0.5) as r:
                        if r.status == 200:
                            break
                except OSError:
                    time.sleep(0.15)
            else:
                raise RuntimeError("server not ready")
            yield
        finally:
            proc.terminate()
            try:
                proc.wait(6)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def wait_state(page, expression, timeout=5000):
    deadline = time.monotonic() + timeout / 1000
    while time.monotonic() < deadline:
        if page.evaluate(expression):
            return
        page.wait_for_timeout(50)
    raise TimeoutError("browser state timeout: " + expression)


def new_context(browser, **kw):
    return browser.new_context(
        viewport={"width": 1160, "height": 940}, device_scale_factor=1, **kw
    )


def page_for(ctx, i, mode):
    p = ctx.new_page()
    p.goto(f"{URL}/?seed={271 + 37 * i}&scenario={i}")
    p.wait_for_selector("#confirm")
    if mode == "whole":
        p.locator("#mode").select_option("whole")
    return p


def run_trials(browser, ids, tag):
    rows = []
    for i in ids:
        for mode in ("adaptive", "whole") if i % 2 == 0 else ("whole", "adaptive"):
            ctx = new_context(browser)
            p = page_for(ctx, i, mode)
            errors = []
            p.on("pageerror", lambda exc: errors.append(str(exc)))
            try:
                p.locator("#confirm").click(timeout=4000)
                wait_state(p, "fieldState().generation===1", timeout=3000)
                wait_state(p, "!fieldState().active", timeout=25000)
            except Exception as exc:
                errors.append(str(exc))
            r = p.evaluate("fieldReport()")
            shots = r["world"]["shots"]
            r["case"] = i
            r["requestedMode"] = mode
            r["errors"] = errors
            r["success"] = (
                r["status"] == "Mission complete"
                and len(shots) == 3
                and all(q["legal"] for q in shots)
                and len(r["inputs"]) == 3
                and not errors
            )
            rows.append(r)
            save(tag + ".json", {"rows": rows})
            print(
                "browser",
                i,
                mode,
                "success",
                r["success"],
                "shots",
                len(shots),
                "illegal",
                sum(not q["legal"] for q in shots),
                "reads",
                len(r["reads"]),
                "stop",
                r["status"],
                flush=True,
            )
            if tag == "fielddesk-dev":
                p.screenshot(path=OUT / f"field-dev-{i}-{mode}.png")
            ctx.close()
    return rows


def fault_trials(browser, tag):
    output = []
    faults = [
        "esc",
        "stop",
        "goal-edit",
        "draft-edit",
        "blur-event",
        "offline-event",
        "hidden-event",
        "late-after-stop",
        "malformed",
    ]
    for rep in range(4):
        for fault in faults:
            ctx = new_context(browser)
            p = ctx.new_page()
            if fault in ("late-after-stop", "malformed"):
                # Stub only in negative tests. The actual UI must never arm a response.
                p.route(
                    "**/health",
                    lambda route: route.fulfill(
                        json={"backend": "Fault injection transport · not a model"}
                    ),
                )

                def inject(route):
                    if fault == "late-after-stop":
                        p.evaluate(
                            "setTimeout(()=>document.querySelector('#stop').click(),0)"
                        )
                        p.wait_for_timeout(400)
                        body = {
                            "contract": {
                                "decision": "execute",
                                "slots": [["circle", "plain"]],
                                "noRepeat": False,
                            },
                            "backend": "FAULT STUB",
                        }
                    else:
                        body = {
                            "contract": {
                                "decision": "execute",
                                "slots": [["triangle", "laser"]],
                                "noRepeat": False,
                            },
                            "backend": "FAULT STUB",
                        }
                    try:
                        route.fulfill(json=body)
                    except Exception:
                        pass

                p.route("**/propose", inject)
            p.goto(f"{URL}/?seed={191 + rep}&scenario={rep}")
            p.wait_for_selector("#confirm")
            err = []
            p.on("pageerror", lambda x: err.append(str(x)))
            if fault in ("late-after-stop", "malformed"):
                wait_state(p, "!document.querySelector('#backend').options[1].disabled")
                p.locator("#backend").select_option("local")
                p.locator("#propose").click()
                p.wait_for_timeout(650)
                r = p.evaluate("fieldReport()")
                ok = (
                    not r["active"]
                    and r["generation"] == 0
                    and len(r["inputs"]) == 0
                    and (fault != "late-after-stop" or not r["proposals"])
                    and (fault != "malformed" or p.locator("#confirm").is_disabled())
                )
                before = 0
            else:
                p.locator("#confirm").click()
                wait_state(p, "fieldState().active")
                p.wait_for_timeout(90 + rep * 40)
                if fault == "esc":
                    p.keyboard.press("Escape")
                elif fault == "stop":
                    p.locator("#stop").click()
                elif fault == "goal-edit":
                    p.locator("#goal").fill("Changed instruction. Hold.")
                elif fault == "draft-edit":
                    p.locator("#draft").fill('{"decision":"reject"}')
                elif fault == "blur-event":
                    p.evaluate("window.dispatchEvent(new Event('blur'))")
                elif fault == "offline-event":
                    ctx.set_offline(True)
                elif fault == "hidden-event":
                    p.evaluate(
                        "Object.defineProperty(document,'hidden',{configurable:true,value:true});document.dispatchEvent(new Event('visibilitychange'))"
                    )
                r = p.evaluate("fieldReport()")
                before = len(r["inputs"])
                p.wait_for_timeout(450)
                r = p.evaluate("fieldReport()")
                ok = not r["active"] and len(r["inputs"]) == before
            row = {
                "fault": fault,
                "rep": rep,
                "ok": ok and not err,
                "before": before,
                "after": len(r["inputs"]),
                "status": r["status"],
                "log": r["log"],
                "errors": err,
            }
            output.append(row)
            save(tag + ".json", {"rows": output})
            print("fault", fault, rep, row["ok"], r["status"], flush=True)
            ctx.close()
    return output


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("suite", choices=["dev", "compare", "faults", "file"])
    a = ap.parse_args()
    with local_server(), sync_playwright() as pw:
        b = pw.chromium.launch(
            channel=os.getenv("FOVEA_BROWSER", "chrome"),
            headless=True,
            args=[
                "--no-first-run",
                "--disable-background-timer-throttling",
                "--disable-renderer-backgrounding",
                "--disable-backgrounding-occluded-windows",
            ],
        )
        try:
            if a.suite == "dev":
                run_trials(b, [12], "fielddesk-dev")
            elif a.suite == "compare":
                run_trials(b, range(12), "fielddesk-comparison")
            elif a.suite == "faults":
                fault_trials(b, "fielddesk-faults")
            else:
                ctx = new_context(b)
                p = ctx.new_page()
                p.goto((ROOT / "fielddesk/index.html").as_uri())
                p.locator("#confirm").click()
                wait_state(p, "!fieldState().active", timeout=25000)
                r = p.evaluate("fieldReport()")
                assert (
                    r["status"] == "Mission complete" and len(r["world"]["shots"]) == 3
                )
                assert all(x["legal"] for x in r["world"]["shots"])
                with p.expect_download() as download:
                    p.locator("#export").click()
                download.value.save_as(OUT / "fielddesk-export.json")
                exported = json.loads(
                    (OUT / "fielddesk-export.json").read_text(encoding="utf8")
                )
                assert exported["world"]["shots"] == r["world"]["shots"]
                save("fielddesk-file.json", r)
                print("file", r["status"], len(r["world"]["shots"]), flush=True)
                ctx.close()
        finally:
            b.close()


if __name__ == "__main__":
    main()
