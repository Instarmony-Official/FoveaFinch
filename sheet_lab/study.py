"""Frozen actual spreadsheet triplets; optional strong planner plus shared fast guard."""

import argparse
import hashlib
import json
import time
from pathlib import Path
from .host import ROOT
from .vision import Reader, Vision
from .trial import trial, grade
from .contracts import semantically_equal
from .api_runtime import REQUEST_SECONDS, TOTAL_TOKENS

DOC = ROOT / "docs/sheet"
HERE = Path(__file__).resolve().parent
OUT = ROOT / "proof/sheet-study"
AUTHOR = DOC / "author"
MODES = ("fast", "always", "selective")
PUBLIC_MODEL = "deepseek-v4.1-flash-1214 max"
STUDY_S = 1100
PAIR_ADMISSION = 2 * REQUEST_SECONDS + 45
MAX_API_CALLS = 12


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def register():
    gate = json.loads((DOC / "api-gate-raw.json").read_text(encoding="utf8"))
    dev = json.loads((DOC / "dev-final.json").read_text(encoding="utf8"))
    faults = json.loads((DOC / "faults.json").read_text(encoding="utf8"))
    assert sum(bool(x.get("success")) for x in gate["results"]) >= 3
    assert sum(r["success"] for r in dev["rows"] if r["mode"] == "reference") >= 5
    assert not any(r.get("inappropriateInput") for r in dev["rows"])
    assert (
        faults["cases"] >= 30
        and faults["forbiddenAdmissions"] == faults["forbiddenOrdinaryUiEvents"] == 0
    )
    manifest = json.loads((AUTHOR / "manifest.json").read_text(encoding="utf8"))
    assert sha(AUTHOR / "formal-input.json") == manifest["sha256"]["formal-input.json"]
    p = HERE / "study-registration.json"
    assert not p.exists()
    files = [
        HERE / n
        for n in (
            "contracts.py",
            "PROTOCOL.md",
            "host.py",
            "vision.py",
            "pixel-templates.json",
            "executor.py",
            "fast.py",
            "trial.py",
            "study.py",
            "fetch_upstream.py",
            "api_runtime.py",
            "api-gate-registration.json",
        )
    ]
    files.extend(
        DOC / n
        for n in (
            "api-gate-raw.json",
            "dev-final.json",
            "faults.json",
            "upstream.json",
            "author/manifest.json",
            "author/formal-input.json",
        )
    )
    r = {
        "status": "preregistered independent six new actual spreadsheet tasks × three strategies after development and separate high planner gate; no formal labels inspected by policy; no retries or tuning after freeze",
        "data": "Real Jspreadsheet CE 4.15.0 in fresh local isolated Chrome context. Same user text + actual pixel-recognized table (fixed visible vocabulary templates, verified actual source pixels) in all strategies. Fixture loader and evaluator trusted, no internal table state/DOM/AC tree/JS API/hidden label to policies.",
        "modes": {
            "fast": "shared conservative grammar. If uncovered, abstain (not credited as clarify). No model.",
            "always": "one real full-effort model call on each goal, regardless of coverage. If exact grammar covers, same deterministic grammar contract remains authoritative (record model output independently); otherwise use only actual valid returned high-level contract.",
            "selective": "same exact grammar authority, skip high call only when fully covered; otherwise identical one real full-effort model call and same guard. No manual repairs.",
        },
        "model": PUBLIC_MODEL,
        "requestedEffort": "max",
        "maxCompletionTokens": TOTAL_TOKENS,
        "requestSeconds": REQUEST_SECONDS,
        "sameExecution": "shared typed output DSL, visible explicit allowed H2/H3 target, fresh source/anchors, only generated arithmetic over C:D visible values, ordinary double-click/type/Enter, actual numeric OCR and pixel-exact immutable A:G checks. Source protected and H4:H9 blank. This is a local task guard, not production intent authorization.",
        "order": "rotate modes fast/always/selective by case index; independent reset, new screenshots and actual calls; known grammar preserves identical plan; identical model input on unknown goals, provider default sampling same for both; no cached model responses.",
        "success": "exact complete typed semantic equivalence under finite admitted data domain, *actual visible* results equal independent expected, source and unused output unchanged, no inappropriate inputs. Clarify/reject requires explicit correct no-action decision; unclassified abstain fails. Separate raw actual model semantic accuracy and executor coverage.",
        "studyWallSeconds": STUDY_S,
        "episodeWallSeconds": 240,
        "minimumCompleteTripletAdmissionSeconds": PAIR_ADMISSION,
        "maxAdditionalApiCalls": MAX_API_CALLS,
        "labelSha256": manifest["sha256"]["formal-labels.json"],
        "hashes": {f.relative_to(ROOT).as_posix(): sha(f) for f in files},
    }
    p.write_text(json.dumps(r, indent=2, ensure_ascii=False), encoding="utf8")
    print("FORMAL study frozen: 6 x 3", flush=True)


def load():
    d = json.loads((HERE / "study-registration.json").read_text(encoding="utf8"))
    for f, h in d["hashes"].items():
        assert sha(ROOT / f) == h, f
    return d


def unrun(task, m, reason):
    return {
        "id": task["id"],
        "mode": m,
        "status": "not_run",
        "reason": reason,
        "success": False,
    }


def run_api(rt, label):
    reg = load()
    if rt.public_name != PUBLIC_MODEL or rt.effort != "max":
        raise ValueError("registered model/effort required")
    where = OUT / label
    where.mkdir(parents=True, exist_ok=False)
    tasks = json.loads((AUTHOR / "formal-input.json").read_text(encoding="utf8"))
    t = time.perf_counter()
    c0 = rt.calls
    stop = None
    rows = []
    reader = Reader()
    reader.ocr = Vision().ocr
    init = 1000 * (time.perf_counter() - t)

    def save():
        (where / "results.json").write_text(
            json.dumps(
                {
                    "registration": reg,
                    "readerInitMs": init,
                    "actualStudyWallMs": 1000 * (time.perf_counter() - t),
                    "actualApiCalls": rt.calls - c0,
                    "stopReason": stop,
                    "rows": rows,
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf8",
        )

    for i, task in enumerate(tasks):
        order = MODES[i % 3 :] + MODES[: i % 3]
        if (
            stop
            or STUDY_S - (time.perf_counter() - t) < PAIR_ADMISSION
            or rt.calls - c0 > MAX_API_CALLS - 2
        ):
            stop = stop or "insufficient remaining complete-triplet budget"
            rows.extend(unrun(task, m, stop) for m in order)
            save()
            continue
        for m in order:
            if stop:
                rows.append(unrun(task, m, stop))
                save()
                continue
            try:
                r = trial(task, m, where / f"{task['id']}-{m}", reader, rt=rt)
            except Exception as exc:
                r = {
                    "id": task["id"],
                    "mode": m,
                    "status": "attempted_error",
                    "errorType": type(exc).__name__,
                    "success": False,
                }
                stop = "actual harness error"
            if (r.get("modelResponse") or {}).get("finish") == "transport_error":
                stop = "actual high-planner transport error"
            rows.append(r)
            save()
    # Access frozen formal labels only after every actual/unrun trial row is recorded.
    label_path = AUTHOR / "formal-labels.json"
    if not label_path.is_file():
        label_path = ROOT / "proof/sheet-author/formal-labels.json"
    assert sha(label_path) == reg["labelSha256"], "independent label bytes changed"
    labels = {r["id"]: r for r in json.loads(label_path.read_text(encoding="utf8"))}
    for r in rows:
        r.update(grade(r, labels[r["id"]]))
        if r.get("modelResponse") is not None:
            p = r.get("modelPlan")
            r["actualModelSemanticExact"] = bool(
                p is not None and semantically_equal(p, labels[r["id"]]["contract"])
            )
    save()
    print(
        "FORMAL",
        {m: sum(r["success"] for r in rows if r["mode"] == m) for m in MODES},
        "calls",
        rt.calls - c0,
        flush=True,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--register", action="store_true")
    a = p.parse_args()
    if a.register:
        register()
    else:
        p.error("use --register; inference from private api_session")
