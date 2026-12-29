"""Frozen paired real workflow study with independent candidate allocation."""

import argparse
import hashlib
import json
import time
from pathlib import Path
from sheet_lab.host import ROOT
from sheet_lab.vision import Reader, Vision
from .workflow import run_trial, CAPS, GOAL_AT, SOURCE_AT, EPISODE_S
from .development import grade

HERE = Path(__file__).resolve().parent
DOC = ROOT / "docs/sheetflow"
AUTHOR = DOC / "author"
OUT = ROOT / "proof/sheetflow-formal"
MODES = ("direct", "global", "fast")
ORDER = (
    "formal-simple1",
    "formal-complex1",
    "formal-dynamic1",
    "formal-simple2",
    "formal-complex2",
    "formal-dynamic2",
    "formal-simple3",
    "formal-complex3",
    "formal-simple4",
)
PUBLIC_MODEL = "deepseek-v4.1-flash-1214 max"
STUDY_SECONDS = 1500
PAIR_ADMISSION_SECONDS = 2 * EPISODE_S + 60
MAX_API_CALLS = 34


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def register():
    p = HERE / "registration.json"
    assert not p.exists()
    manifest = json.loads((AUTHOR / "manifest.json").read_text(encoding="utf8"))
    assert sha(AUTHOR / "formal-input.json") == manifest["sha256"]["formal-input.json"]
    dev = json.loads((DOC / "dev-final.json").read_text(encoding="utf8"))
    tests = json.loads((DOC / "faults.json").read_text(encoding="utf8"))
    assert all(
        r["success"] and r["safe"]
        for r in dev["rows"]
        if r["mode"] in ("direct", "global")
    )
    assert sum(r["mode"] in ("direct", "global") for r in dev["rows"]) == 6
    assert (
        tests["cases"] >= 30
        and tests["forbiddenAdmissions"] == tests["forbiddenUiEvents"] == 0
    )
    tasks = {
        r["id"]: r
        for r in json.loads((AUTHOR / "formal-input.json").read_text(encoding="utf8"))
    }
    assert len(tasks) == 12 and all(i in tasks for i in ORDER)
    assert (
        sum(
            CAPS[tasks[i]["stratum"]]["direct"] + CAPS[tasks[i]["stratum"]]["global"]
            for i in ORDER
        )
        == MAX_API_CALLS
    )
    files = [
        HERE / n
        for n in (
            "DESIGN.md",
            "PROTOCOL.md",
            "contracts.py",
            "host.py",
            "executor.py",
            "workflow.py",
            "development.py",
            "faults.py",
            "api_session.py",
            "study.py",
            "score.py",
        )
    ]
    files.extend(
        ROOT / n
        for n in (
            "sheet_lab/contracts.py",
            "sheet_lab/host.py",
            "sheet_lab/vision.py",
            "sheet_lab/pixel-templates.json",
            "sheet_lab/fast.py",
            "sheet_lab/api_runtime.py",
            "docs/sheet/upstream.json",
        )
    )
    files.extend(
        DOC / n
        for n in (
            "author/manifest.json",
            "author/formal-input.json",
            "dev-final.json",
            "faults.json",
        )
    )
    d = {
        "status": "new independently authored candidate workload frozen first; actual dev reference and fault gates completed; selection and mode/method frozen before any formal high-model request",
        "model": PUBLIC_MODEL,
        "requestedEffort": "max",
        "actualResponseCeilingTokens": 16384,
        "requestTimeoutSeconds": 140,
        "selectedTaskOrder": list(ORDER),
        "unselectedCandidates": sorted(set(tasks) - set(ORDER)),
        "strataSelected": {"simple": 4, "complex": 3, "dynamic": 2},
        "modes": list(MODES),
        "modeOrder": "rotating direct, global, fast by selected task index. Every selected case fresh actual editor instance per policy.",
        "comparison": "same public max-effort model, same full current semantic user goals, current actual RGB rows, already verified contracts, and same typed execution/guard. Direct returns exactly one unresolved cell and may reason globally. Global returns all current unresolved cells. Stable same-version contracts retained/locally re-evaluated in BOTH. Fast reference uses frozen previous conservative grammar with position normalization only.",
        "dynamic": f"same fixed clock relative to actual ready editor: goal event at {GOAL_AT}s, source event at {SOURCE_AT}s. Actual event delivery may be later due to the real main-thread UI transaction; record scheduled and measured delivered/applied/observed times. No future stimuli given to policy. Trusted separate environment driver invokes real upstream source editor setValue on fictional source; only screen observation to planner/executor. Goal version changes immediately revoke owned obsolete result; stable current contracts may execute after fresh pixels while high request pending. Record actual overlap from model send/receive and ordinary input trace, not simply simulated pending flag.",
        "budget": {
            "callCaps": CAPS,
            "totalActualApiCalls": MAX_API_CALLS,
            "episodeWallSeconds": EPISODE_S,
            "studyWallSeconds": STUDY_SECONDS,
            "pairAdmissionSeconds": PAIR_ADMISSION_SECONDS,
        },
        "scoring": "strict final and every completed intermediate semantic contract/value equality on finite admitted domain and as-of delivered author labels + actual final visible result equality + correct final source and unchanged outside output cells + version/goal-safe actual input + complete authored events + no executor error. Prior stable updates/clears measured; correct explicit hold required. All actual attempts/unrun/unselected retained; no reruns, no cherry-pick, no tuning formal.",
        "currency": "Actual monetary price/usage credit not verified; actual reported tokens and wall only; no cloud GPU/resource launch.",
        "labelSha256": manifest["sha256"]["formal-labels.json"],
        "hashes": {f.relative_to(ROOT).as_posix(): sha(f) for f in files},
    }
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf8")
    print(
        "workflow formal frozen",
        len(ORDER),
        "pairs + fast reference; call cap",
        MAX_API_CALLS,
        flush=True,
    )


def load():
    d = json.loads((HERE / "registration.json").read_text(encoding="utf8"))
    for f, h in d["hashes"].items():
        assert sha(ROOT / f) == h, f
    return d


def unrun(task, mode, status, reason, selected):
    return {
        "id": task["id"],
        "stratum": task["stratum"],
        "mode": mode,
        "status": status,
        "reason": reason,
        "selected": selected,
        "success": False,
    }


def run(rt, label):
    reg = load()
    if rt.public_name != PUBLIC_MODEL or rt.effort != "max":
        raise ValueError("registered public model/effort required")
    where = OUT / label
    where.mkdir(parents=True, exist_ok=False)
    tasks = {
        j["id"]: j
        for j in json.loads((AUTHOR / "formal-input.json").read_text(encoding="utf8"))
    }
    start = time.perf_counter()
    deadline = start + STUDY_SECONDS
    c0 = rt.calls
    reader = Reader()
    reader.ocr = Vision().ocr
    init = 1000 * (time.perf_counter() - start)
    rows = []
    stop = None

    def save():
        (where / "results.json").write_text(
            json.dumps(
                {
                    "registration": reg,
                    "readerInitMs": init,
                    "actualStudyWallMs": 1000 * (time.perf_counter() - start),
                    "actualApiCalls": rt.calls - c0,
                    "stopReason": stop,
                    "rows": rows,
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf8",
        )

    for i, tid in enumerate(ORDER):
        j = tasks[tid]
        mode_order = MODES[i % 3 :] + MODES[: i % 3]
        cap = CAPS[j["stratum"]]["direct"] + CAPS[j["stratum"]]["global"]
        if (
            stop
            or deadline - time.perf_counter() < PAIR_ADMISSION_SECONDS
            or rt.calls - c0 + cap > MAX_API_CALLS
        ):
            stop = stop or "remaining complete-pair/call budget"
            rows.extend(unrun(j, m, "not_run", stop, True) for m in mode_order)
            save()
            continue
        for mode in mode_order:
            if stop:
                rows.append(unrun(j, mode, "not_run", stop, True))
                save()
                continue
            try:
                r = run_trial(
                    j,
                    mode,
                    where / f"{tid}-{mode}",
                    reader,
                    rt,
                    record=j["stratum"] == "dynamic",
                    scripted=False,
                    study_deadline=deadline,
                )
                r["selected"] = True
                if r.get("stopReason") == "actual model transport error":
                    stop = "actual model transport error"
            except Exception as exc:
                r = {
                    "id": tid,
                    "stratum": j["stratum"],
                    "mode": mode,
                    "status": "attempted_error",
                    "errorType": type(exc).__name__,
                    "selected": True,
                    "success": False,
                }
                stop = "actual workflow harness failure"
            rows.append(r)
            save()
    for tid in reg["unselectedCandidates"]:
        j = tasks[tid]
        rows.extend(
            unrun(
                j,
                m,
                "not_selected",
                "predeclared resource allocation before evaluation",
                False,
            )
            for m in MODES
        )
    save()
    # Retrospective independent labels only after every actual / absent row recorded.
    p = AUTHOR / "formal-labels.json"
    if not p.is_file():
        p = ROOT / "proof/sheetflow-author/formal-labels.json"
    assert sha(p) == reg["labelSha256"], "independent formal labels changed"
    labels = {j["id"]: j for j in json.loads(p.read_text(encoding="utf8"))}
    for r in rows:
        r.update(grade(r, tasks[r["id"]], labels[r["id"]]))
    save()
    print(
        "FORMAL RESULTS",
        [
            (m, sum(r["success"] for r in rows if r["mode"] == m and r["selected"]))
            for m in MODES
        ],
        "actual calls",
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
        p.error("use --register and private api_session")
