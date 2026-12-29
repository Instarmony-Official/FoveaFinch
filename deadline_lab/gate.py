"""Eight registered development jobs; retain all attempts including holds."""

import json, time, argparse
from pathlib import Path
from PIL import Image
from .harness import Task, measure_browser
from .cache import CachedVision
from .candidate import compile_intent
from .execute import FastExecutor
from .guard import digest

OUT = Path(__file__).resolve().parents[1] / "proof/deadline-gate"
JOBS = [
    (fam, s)
    for fam in (
        "click-button",
        "enter-text",
        "click-checkboxes-transfer",
        "form-sequence",
    )
    for s in (701, 702)
]


def trial(fam, seed, vision, where, mode="train"):
    vision.clear()
    with measure_browser() as browser, Task(fam, seed, mode) as e:
        f = e.observe()
        Image.fromarray(f.rgb).save(where / f"{fam}-{seed}-start.png")
        started = time.perf_counter()
        pr = compile_intent(f.utterance)
        parse_ms = (time.perf_counter() - started) * 1000
        x = FastExecutor(e, vision, pr) if pr else None
        reason = x.run() if x else "candidate rejects unsupported whole utterance"
        if (
            x
            and reason == "contract exhausted or held"
            and not e.finished
            and x.lease.index == len(pr.tickets)
        ):
            for _ in range(3):
                if e.finished:
                    break
                e.step("none")
        result = e.result()
        Image.fromarray(e.observe().rgb).save(where / f"{fam}-{seed}-end.png")
        row = {
            "task": fam,
            "seed": seed,
            "utterance": f.utterance,
            "initialHash": digest(f),
            "parseMs": parse_ms,
            "proposal": list(pr.tickets) if pr else None,
            "exactSelection": pr.exact_selection if pr else None,
            "history": x.history if x else [],
            "reason": reason,
            "result": result,
            "guardEvents": x.guard.events if x else [],
            "actualInputs": x.guard.inputs if x else [],
            "leaseEvents": x.lease.events if x else [],
            "views": x.views if x else [],
            "vision": vision.stats,
            "browser": browser,
            "success": result["rawFinalReward"] == 1
            and result["terminated"]
            and result["wallMs"] <= result["timerMs"],
        }
        print(
            fam,
            seed,
            repr(f.utterance),
            row["success"],
            reason,
            result["wallMs"],
            flush=True,
        )
        return row


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--label", required=True)
    a = p.parse_args()
    if not a.label.isalnum():
        raise RuntimeError("label")
    where = OUT / a.label
    where.mkdir(parents=True, exist_ok=False)
    v = CachedVision()
    rows = []
    t = time.perf_counter()
    for fam, seed in JOBS:
        try:
            r = trial(fam, seed, v, where)
        except Exception as exc:
            r = {
                "task": fam,
                "seed": seed,
                "success": False,
                "exception": type(exc).__name__,
                "reason": str(exc),
            }
            print("ERROR", r, flush=True)
        rows.append(r)
        (where / "gate.json").write_text(
            json.dumps(
                {
                    "developmentOnly": True,
                    "planned": JOBS,
                    "rows": rows,
                    "wallMs": (time.perf_counter() - t) * 1000,
                    "success": sum(r["success"] for r in rows),
                },
                indent=2,
            ),
            encoding="utf8",
        )
    print("gate success", sum(r["success"] for r in rows), "/", len(JOBS), flush=True)


if __name__ == "__main__":
    main()
