"""Post-diagnostic real full-thinking local model comparison on two disclosed cases.

No author plan or diagnostic outcome enters model inputs. Both modes use the
same pixel-derived visible tile descriptors and same actual editor executor.
"""

import argparse, hashlib, json, time
from pathlib import Path
from PIL import Image
import numpy as np
from dispatch_lab.runtime import Runtime, failed, REQUEST_SECONDS
from .host import Editor, ROOT
from .executor import Executor, LocalOCR
from .pixels import transform, op_valid, equal, digest
from .visible_tiles import VisibleTiles, TILE
from .reactive import distance
from .diagnostic import load as diagnostic_freeze

HERE = Path(__file__).resolve().parent
DOC = ROOT / "docs/editor"
OUT = ROOT / "proof/editor-model"
IDS = ("T03", "T07")
MODES = ("whole", "direct")
EPISODE_S = 360
STUDY_S = 1100
ADMIT_PAIR_S = 760
MAX_CALLS = 7
BASE_SYSTEM = """You control an isolated real Paint asset-preparation workflow. The user supplies a visible reference.
Only the following typed editing actions are allowed:
{"op":"rotate","degrees":90|180|270} clockwise, {"op":"flip","axis":"horizontal"|"vertical"},
{"op":"invert"}, {"op":"trim","width":positive_smaller_or_equal_integer,"height":positive_smaller_or_equal_integer}.
Trim retains the TOP LEFT rectangle and shrinks at least one dimension. No arbitrary crop coordinate, enlarge, clipboard, draw, new file, code, or direct save.
Input includes current and visible-reference image grids. Each cell is a 24x24 actual RGB tile represented losslessly for equality/pose by token "identity:orientation:inverted": same identity means same canonical visible tile; orientation o=0..7, inverted bit i=0/1. Equal token means exact same actual tile. Rows top to bottom, columns left to right.
A whole-image clockwise rotation R90 reorders grid cells clockwise AND maps each tile orientation via the supplied transition table; R180/R270 analogous. H reverses columns and maps orientation via H; V reverses rows and maps orientation via V. Invert toggles the inversion bit without moving cells. Trim retains upper-left cells, width and height in pixels (multiples of 24); ensure eventual reference dimensions remain possible. All target information is visible in the reference grid and dimensions. No hidden answer is available.
Reason thoroughly with your full native reasoning budget to reach exact same tile identities, orientation and inversion in the target grid before the remaining action budget is used. Do not issue speculative unsafe or unsupported actions. The real editor will verify each actual step from visible RGB, and Save only on exact goal. If you cannot find a supported action, output {"hold":true}."""
WHOLE = (
    BASE_SYSTEM
    + '\nReturn one JSON object with a complete up-to-remaining-length action sequence exactly {"actions":[...]} or {"hold":true}. Do not return prose outside JSON. Think through the globally required orientation/crop sequence; do not assume trimming a wrong region can recover.'
)
DIRECT = (
    BASE_SYSTEM
    + '\nYou may reason about the entire task, but return exactly ONE next typed action as {"action":{...}} or {"hold":true}. The real post-action pixels will be observed again before your next request. Do not return prose outside JSON.'
)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def register():
    diagnostic_freeze()
    d = json.loads((DOC / "diagnostic-raw.json").read_text(encoding="utf8"))
    if len(d["rows"]) != 16 or sum(
        r["success"] for r in d["rows"] if r["mode"] == "author"
    ) <= sum(r["success"] for r in d["rows"] if r["mode"] == "reactive"):
        raise RuntimeError("no completed positive oracle diagnostic")
    p = HERE / "model-registration.json"
    if p.exists():
        raise RuntimeError("model registration exists")
    files = [
        HERE / "model_followup.py",
        HERE / "visible_tiles.py",
        HERE / "freeze.json",
        DOC / "diagnostic-raw.json",
        ROOT / "dispatch_lab/runtime.py",
    ]
    r = {
        "status": "targeted follow-up registered after public oracle diagnostic, before any actual model request; not blind/held-out",
        "ids": list(IDS),
        "rationale": "two disclosed demonstrated oracle-margin strata: T03 full orientation+palette, T07 interior trim+orientation+palette; no choosing from model outcomes",
        "modes": list(MODES),
        "order": "T03 direct then whole, T07 whole then direct",
        "sameModel": "Qwen3-8B-Q6_K official GGUF / llama.cpp b13741 Vulkan / native thinking 4096 completion / 8192 context, deterministic greedy server",
        "sameInputs": "actual visible RGB compressed into exact tile identity/orientation/inversion grid from the provided reference and current 24px lattice; generic orientation transition table; same history and local executor. No task generator, author plans, expected sequence, diagnostic outcomes or UI internals in model context.",
        "legalAction": "same editing macro vocabulary; trim must align to visible 24px lattice and preserve attainable reference dimensions. Whole emits sequence, direct emits one action per request; both max seven full model requests and seven verified macros; no fallback to author/greedy; bad schema/illegal action held and may request again.",
        "episodeSeconds": EPISODE_S,
        "studySeconds": STUDY_S,
        "admitPairSeconds": ADMIT_PAIR_S,
        "maxCalls": MAX_CALLS,
        "callAdmission": "do not start a request unless >=165s remains in same episode and total study; full reasoning budget retained, no slicing. A timeout/error or unrun row retained.",
        "success": "exact actual downloaded RGB PNG, no model-generated image substitute",
        "hashes": {f.relative_to(ROOT).as_posix(): sha(f) for f in files},
    }
    p.write_text(json.dumps(r, indent=2), encoding="utf8")
    print("model followup frozen", IDS)


def load():
    diagnostic_freeze()
    d = json.loads((HERE / "model-registration.json").read_text(encoding="utf8"))
    for f, h in d["hashes"].items():
        if sha(ROOT / f) != h:
            raise RuntimeError("changed model followup method " + f)
    return d


class WideEditor(Editor):
    """Same trusted editor transport, separate total model-wait allowance."""

    def allow(self):
        if (
            self.stopped
            or not self.page.url.startswith(self.host.origin + "/")
            or len(self.ctx.pages) != 1
        ):
            raise RuntimeError("input outside owned local editor")
        if len(self.trace) >= 120 or time.perf_counter() - self.started > EPISODE_S:
            raise RuntimeError("model-followup UI primitive or wall budget")


def decode(raw, mode):
    try:
        s = raw.strip()
        if s.startswith("```json\n") and s.endswith("\n```"):
            s = s[8:-4].strip()
        d = json.loads(s)
        if d == {"hold": True}:
            return "hold"
        if not isinstance(d, dict):
            return None
        if mode == "whole" and set(d) == {"actions"} and isinstance(d["actions"], list):
            return d["actions"]
        if mode == "direct" and set(d) == {"action"}:
            return [d["action"]]
    except (ValueError, TypeError, KeyError):
        pass
    return None


def legal(plan, a, target, remaining):
    if not isinstance(plan, list) or not 1 <= len(plan) <= remaining:
        return False, "invalid sequence length"
    t = a.copy()
    th, tw = target.shape[:2]
    for o in plan:
        if not op_valid(o, t):
            return False, "unsupported or out-of-bounds action"
        if o["op"] == "trim" and (o["width"] % TILE or o["height"] % TILE):
            return False, "use visible 24px lattice-aligned trim dimensions"
        t = transform(t, o)
        h, w = t.shape[:2]
        if not ((h >= th and w >= tw) or (h >= tw and w >= th)):
            return False, "trim makes reference extent unattainable"
    return True, "valid typed sequence"


def trial(rt, ocr, task, mode, where, study_start):
    folder = HERE / "tasks" / task
    fixture = folder / "input.png"
    target = np.array(Image.open(folder / "reference.png").convert("RGB"))
    start = time.perf_counter()
    responses = []
    with WideEditor(fixture, where) as e:
        setup = (time.perf_counter() - start) * 1000
        t = time.perf_counter()
        ex = Executor(e, ocr)
        e.capture("initial-screen")
        a = ex.observe()
        if not equal(
            a,
            np.array(
                Image.open(
                    DOC / "author-visible" / task / "observed-canvas.png"
                ).convert("RGB")
            ),
        ):
            raise RuntimeError("actual visible start changed")
        initialHash = digest(a)
        enc = VisibleTiles(a, target)
        feedback = None
        reason = ""
        error = None
        while (
            not equal(a, target)
            and not ex.stopped
            and len(ex.history) < 7
            and len(responses) < MAX_CALLS
        ):
            ep_remaining = EPISODE_S - (time.perf_counter() - t)
            study_remaining = STUDY_S - (time.perf_counter() - study_start)
            if min(ep_remaining, study_remaining) < REQUEST_SECONDS:
                reason = "insufficient remaining full-model-call admission budget"
                break
            rem = 7 - len(ex.history)
            packet = enc.packet(a, target, rem)
            packet["actualPreviouslyExecutedMacros"] = [r["macro"] for r in ex.history]
            if feedback:
                packet["feedback"] = feedback
            sent = time.perf_counter()
            try:
                r = rt.infer(
                    WHOLE if mode == "whole" else DIRECT,
                    json.dumps(packet, separators=(",", ":")),
                )
            except Exception as exc:
                r = failed(exc, sent)
            plan = (
                decode(r["raw"], mode) if r.get("finish") != "transport_error" else None
            )
            if plan == "hold":
                ok = False
                feedback = "explicit model hold"
            else:
                ok, feedback = legal(plan, a, target, rem)
            # Shape legality only, not secretly solving the goal. Record
            # predicted exactness from visible pixels as a diagnostic, execute
            # every legal sequence/next action with the common verifier.
            predicted = None
            if ok:
                pred = a.copy()
                for o in plan:
                    pred = transform(pred, o)
                predicted = bool(equal(pred, target))
            responses.append(
                {
                    **r,
                    "input": packet,
                    "decoded": plan,
                    "typedLegal": ok,
                    "validation": feedback,
                    "visiblePredictedExact": predicted,
                    "sentAtMs": (sent - t) * 1000,
                    "receivedAtMs": (time.perf_counter() - t) * 1000,
                }
            )
            print(
                task,
                mode,
                "call",
                len(responses),
                r.get("finish"),
                r.get("elapsedMs"),
                "legal",
                ok,
                "pred",
                predicted,
                flush=True,
            )
            if r.get("finish") == "transport_error":
                reason = "model transport error"
                break
            if plan == "hold":
                reason = "model expressly held"
                break
            if not ok:
                feedback = "Previous response rejected: " + feedback
                continue
            for o in plan:
                if not ex.perform(o, a):
                    reason = "actual executor hold"
                    break
                a = ex.observe()
                if equal(a, target):
                    break
            if ex.stopped:
                break
            feedback = "Latest actual visible editor raster supplied; continue only if not equal to reference."
        if equal(a, target):
            reason = "exact visible goal match"
        elif not reason:
            reason = "call or macro ceiling"
        output = None
        matched = False
        try:
            a = ex.observe()
            matched = equal(a, target)
            finaldist = distance(a, target)
            Image.fromarray(a).save(where / "final-visible-canvas.png")
        except Exception as exc:
            finaldist = None
            error = type(exc).__name__ + ": " + str(exc)
        if matched and not ex.stopped:
            try:
                output = ex.save(target)
            except Exception as exc:
                error = type(exc).__name__ + ": " + str(exc)
        if matched and output is None:
            reason = "real PNG export failed"
        raw_success = False
        download = None
        if output:
            with Image.open(output) as im:
                png = im.format == "PNG"
                arr = np.array(im.convert("RGB"))
            raw_success = png and equal(arr, target)
            download = {
                "fileSha": sha(output),
                "shape": list(arr.shape),
                "isPng": png,
                "exact": raw_success,
            }
        e.capture("final-screen")
        r = {
            "id": task,
            "mode": mode,
            "status": "attempted",
            "success": raw_success,
            "visibleMatched": matched,
            "visibleDistance": finaldist,
            "reason": reason,
            "error": error,
            "initialRgbSha": initialHash,
            "referenceRgbSha": digest(target),
            "actualTaskWallMs": (time.perf_counter() - t) * 1000,
            "setupMs": setup,
            "firstUiInputMs": e.trace[0]["atMs"] if e.trace else None,
            "actualUiTrace": e.trace,
            "macroHistory": ex.history,
            "download": download,
            "model": responses,
            "blockedNonlocalRequests": e.blocked,
        }
    print(
        task,
        mode,
        "FINAL",
        r["success"],
        reason,
        len(ex.history),
        round(r["actualTaskWallMs"]),
        flush=True,
    )
    return r


def run(label):
    d = load()
    where = OUT / label
    where.mkdir(parents=True, exist_ok=False)
    t = time.perf_counter()
    rows = []
    stop = None
    meta = {"registration": d}

    def unrun(task, m, why):
        return {
            "id": task,
            "mode": m,
            "status": "not_run",
            "reason": why,
            "success": False,
        }

    def save():
        (where / "results.json").write_text(
            json.dumps(
                {
                    "metadata": {
                        **meta,
                        "elapsedMs": (time.perf_counter() - t) * 1000,
                        "stopReason": stop,
                    },
                    "rows": rows,
                },
                indent=2,
            ),
            encoding="utf8",
        )

    try:
        ocr = LocalOCR()
        with Runtime("editor-followup") as rt:
            meta["runtimeInitMs"] = rt.init_ms
            for i, task in enumerate(IDS):
                modes = ("direct", "whole") if i == 0 else ("whole", "direct")
                if stop or STUDY_S - (time.perf_counter() - t) < ADMIT_PAIR_S:
                    stop = stop or "insufficient study budget to admit complete pair"
                    rows.extend(unrun(task, m, stop) for m in modes)
                    save()
                    continue
                for m in modes:
                    if stop:
                        rows.append(unrun(task, m, stop))
                        save()
                        continue
                    try:
                        r = trial(rt, ocr, task, m, where / f"{task}-{m}", t)
                    except Exception as exc:
                        r = {
                            **unrun(task, m, type(exc).__name__),
                            "status": "attempted_error",
                            "exception": str(exc),
                        }
                        stop = "harness failure"
                    if any(
                        q.get("finish") == "transport_error" for q in r.get("model", [])
                    ):
                        stop = "model transport error"
                    rows.append(r)
                    save()
    except Exception as exc:
        stop = "runtime startup/study failed: " + type(exc).__name__
    finally:
        done = {(r["id"], r["mode"]) for r in rows}
        for task in IDS:
            for m in MODES:
                if (task, m) not in done:
                    rows.append(unrun(task, m, stop or "incomplete study"))
        save()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--register", action="store_true")
    p.add_argument("--run")
    a = p.parse_args()
    if a.register:
        register()
    elif a.run and a.run.isalnum():
        run(a.run)
    else:
        p.error("specify --register or --run LABEL")
