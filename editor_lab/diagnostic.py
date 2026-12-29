"""Frozen reactive versus independently authored visible-plan diagnostic."""

import argparse, hashlib, json, time
from pathlib import Path
from PIL import Image
import numpy as np
from .host import Editor, ROOT
from .executor import Executor, LocalOCR
from .reactive import reactive, distance
from .pixels import digest, transform, equal

HERE = Path(__file__).resolve().parent
DOC = ROOT / "docs/editor"
OUT = ROOT / "proof/editor-diagnostic"
FILES = (
    "editor_lab/host.py",
    "editor_lab/pixels.py",
    "editor_lab/executor.py",
    "editor_lab/reactive.py",
    "editor_lab/diagnostic.py",
    "editor_lab/PROTOCOL.md",
    "editor_lab/registration.json",
    "editor_lab/faults.py",
    "docs/editor/author-plans.json",
)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def freeze():
    reg = json.loads((HERE / "registration.json").read_text(encoding="utf8"))
    plans = json.loads((DOC / "author-plans.json").read_text(encoding="utf8"))
    assert [r["id"] for r in plans["rows"]] == [r["id"] for r in reg["rows"]]
    checks = []
    for j, p in zip(reg["rows"], plans["rows"]):
        a = np.array(
            Image.open(
                DOC / "author-visible" / j["id"] / "observed-canvas.png"
            ).convert("RGB")
        )
        target = np.array(
            Image.open(HERE / "tasks" / j["id"] / "reference.png").convert("RGB")
        )
        current = a.copy()
        assert 1 <= len(p["plan"]) <= reg["maxEditingMacros"] and p["verifiedExact"]
        for o in p["plan"]:
            current = transform(current, o)
        assert equal(current, target), j["id"]
        checks.append(
            {
                "id": j["id"],
                "verifiedFromVisiblePixels": True,
                "planActions": len(p["plan"]),
                "initialRgbSha": digest(a),
                "referenceRgbSha": digest(target),
            }
        )
    hashes = {p: sha(ROOT / p) for p in FILES}
    for f in (HERE / "anchors").glob("*"):
        hashes[f.relative_to(ROOT).as_posix()] = sha(f)
    for j in reg["rows"]:
        for n in ("input.png", "reference.png"):
            f = HERE / "tasks" / j["id"] / n
            hashes[f.relative_to(ROOT).as_posix()] = sha(f)
        for n in ("initial-screen.png", "observed-canvas.png", "visible-reference.png"):
            f = DOC / "author-visible" / j["id"] / n
            hashes[f.relative_to(ROOT).as_posix()] = sha(f)
    data = {
        "status": "frozen before any A/B actual trial execution",
        "files": hashes,
        "checks": checks,
        "author": "independent visible-pixel author; exact offline transform/rectangle search, PIL replay verification; not model inference or human timing",
        "authorAlgorithmMs": 257,
        "authorTimingCaveat": "algorithm only, not agent overhead or measured deployment latency",
    }
    out = HERE / "freeze.json"
    if out.exists():
        raise RuntimeError("already frozen")
    out.write_text(json.dumps(data, indent=2), encoding="utf8")
    print("all eight independent visible author plans verified before run")


def load():
    d = json.loads((HERE / "freeze.json").read_text(encoding="utf8"))
    for p, h in d["files"].items():
        if sha(ROOT / p) != h:
            raise RuntimeError("frozen method/packet changed " + p)
    return d


def author(ex, target, plan):
    a = ex.observe()
    for o in plan:
        if equal(a, target):
            break
        if not ex.perform(o, a):
            return "executor hold", []
        a = ex.observe()
    return (
        "exact visible goal match" if equal(a, target) else "author visible mismatch"
    ), []


def trial(j, mode, plan, where, ocr, policy=None):
    task = j["id"]
    folder = HERE / "tasks" / task
    fixture = folder / "input.png"
    target = np.array(Image.open(folder / "reference.png").convert("RGB"))
    t = time.perf_counter()
    with Editor(fixture, where) as e:
        setup = (time.perf_counter() - t) * 1000
        tasktime = time.perf_counter()
        ex = Executor(e, ocr)
        e.capture("initial-screen")
        a = ex.observe()
        # Verify actual initialization against the authorized fixture, then
        # the controller uses only the screenshot pixels and visible target.
        if not equal(a, np.array(Image.open(fixture).convert("RGB"))):
            raise RuntimeError("fixture visible load mismatch")
        error = None
        result = {
            "id": task,
            "mode": mode,
            "initialRgbSha": digest(a),
            "targetRgbSha": digest(target),
            "setupMs": setup,
            "bootstrapTrace": e.bootstrap_trace,
        }
        if not equal(
            a,
            np.array(
                Image.open(
                    DOC / "author-visible" / task / "observed-canvas.png"
                ).convert("RGB")
            ),
        ):
            raise RuntimeError(
                "actual initial observation differs from author's visible packet"
            )
        try:
            if mode == "reactive":
                reason, decisions = reactive(ex, target)
            elif mode == "author":
                reason, decisions = author(ex, target, plan)
            else:
                reason, decisions = policy(ex, target)
        except Exception as er:
            reason = "controller exception"
            decisions = []
            error = type(er).__name__ + ": " + str(er)
        try:
            final = ex.observe()
            visible_match = equal(final, target)
            final_distance = distance(final, target)
            Image.fromarray(final).save(where / "final-visible-canvas.png")
        except Exception as er:
            visible_match = False
            final_distance = None
            final = None
            if error is None:
                error = type(er).__name__ + ": " + str(er)
        output = None
        if visible_match and not ex.stopped:
            try:
                output = ex.save(target)
            except Exception as er:
                error = type(er).__name__ + ": " + str(er)
        if visible_match and output is None:
            reason = "real PNG export failed"
        raw_success = False
        download = None
        if output:
            try:
                with Image.open(output) as im:
                    png = im.format == "PNG"
                    arr = np.array(im.convert("RGB"))
                raw_success = png and equal(arr, target)
                download = {
                    "file": output.name,
                    "fileSha": sha(output),
                    "isPng": png,
                    "shape": list(arr.shape),
                    "rgbSha": digest(arr),
                    "exact": raw_success,
                }
            except Exception as er:
                error = type(er).__name__ + ": " + str(er)
        e.capture("final-screen")
        w = (time.perf_counter() - tasktime) * 1000
        result.update(
            {
                "status": "attempted",
                "success": raw_success,
                "visibleMatched": visible_match,
                "visibleDistance": final_distance,
                "reason": reason,
                "error": error,
                "download": download,
                "macroHistory": ex.history,
                "decisions": decisions,
                "actualUiTrace": e.trace,
                "firstUiInputMs": e.trace[0]["atMs"] if e.trace else None,
                "actualTaskWallMs": w,
                "blockedNonlocalRequests": e.blocked,
                "authorPlan": plan if mode == "author" else None,
            }
        )
    print(
        task,
        mode,
        result["success"],
        result["visibleMatched"],
        reason,
        len(result["macroHistory"]),
        round(w),
        flush=True,
    )
    return result


def run(label):
    load()
    reg = json.loads((HERE / "registration.json").read_text(encoding="utf8"))
    plans = {
        r["id"]: r["plan"]
        for r in json.loads((DOC / "author-plans.json").read_text())["rows"]
    }
    out = OUT / label
    out.mkdir(exist_ok=False, parents=True)
    t = time.perf_counter()
    ocr = LocalOCR()
    ocr_init = (time.perf_counter() - t) * 1000
    rows = []
    for i, j in enumerate(reg["rows"]):
        for mode in ("reactive", "author") if i % 2 == 0 else ("author", "reactive"):
            try:
                r = trial(j, mode, plans[j["id"]], out / f"{j['id']}-{mode}", ocr)
            except Exception as e:
                r = {
                    "id": j["id"],
                    "mode": mode,
                    "status": "attempted_error",
                    "success": False,
                    "reason": type(e).__name__ + ": " + str(e),
                }
                print("ERROR", r, flush=True)
            rows.append(r)
            (out / "results.json").write_text(
                json.dumps(
                    {
                        "registration": reg,
                        "ocrInitMs": ocr_init,
                        "actualStudyWallMs": (time.perf_counter() - t) * 1000,
                        "rows": rows,
                    },
                    indent=2,
                ),
                encoding="utf8",
            )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--freeze", action="store_true")
    p.add_argument("--run")
    a = p.parse_args()
    if a.freeze:
        freeze()
    elif a.run and a.run.isalnum():
        run(a.run)
    else:
        p.error("specify --freeze or --run LABEL")
