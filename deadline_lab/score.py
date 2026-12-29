"""Postprocess actual Lab 008 results; no benchmark or model required."""

import argparse, json, statistics
from pathlib import Path
from compiler_lab.metrics import percentile

ROOT = Path(__file__).resolve().parents[1]


def summary(rows):
    attempted = [r for r in rows if r["status"] != "not_run"]
    actual = [r for r in attempted if r.get("result")]
    model = [q for r in actual for q in r.get("model", [])]
    inputs = [q for r in actual for q in r.get("actualInputs", [])]
    first = [r["actualInputs"][0]["atMs"] for r in actual if r.get("actualInputs")]
    vision = [q for r in actual for q in r.get("vision", [])]
    terminal = [r for r in actual if r["result"]["terminated"]]
    return {
        "planned": len(rows),
        "attempted": len(attempted),
        "notRun": len(rows) - len(attempted),
        "errors": sum(r["status"] == "attempted_error" for r in attempted),
        "success": sum(r["success"] for r in attempted),
        "terminal": len(terminal),
        "rawRewardMeanTerminal": statistics.mean(
            [
                r["result"]["rawFinalReward"]
                for r in terminal
                if r["result"]["rawFinalReward"] is not None
            ]
        )
        if any(r["result"]["rawFinalReward"] is not None for r in terminal)
        else None,
        "originalRewardMeanTerminal": statistics.mean(
            [
                r["result"]["finalReward"]
                for r in terminal
                if r["result"]["finalReward"] is not None
            ]
        )
        if any(r["result"]["finalReward"] is not None for r in terminal)
        else None,
        "ordinaryInputCount": len(inputs),
        "firstActionMs": percentile(first),
        "freshAgeMs": percentile([q["ageMs"] for q in inputs]),
        "taskActiveMs": percentile([r["taskActiveWallMs"] for r in actual]),
        "totalTaskActiveMs": sum(r["taskActiveWallMs"] for r in actual),
        "resourceWallMs": sum(r["resourceWallMs"] for r in actual),
        "visionTotalMs": sum(q["totalMs"] for q in vision),
        "visionGroups": {
            k: percentile([q["totalMs"] for q in vision if q["cache"] == k])
            for k in sorted(set(q["cache"] for q in vision))
        },
        "modelCalls": len(model),
        "modelWallMs": sum(q.get("elapsedMs", 0) for q in model),
        "knownInputTokens": sum(q.get("inputTokens") or 0 for q in model),
        "knownOutputTokens": sum(q.get("outputTokens") or 0 for q in model),
        "unknownUsage": sum(
            q.get("inputTokens") is None or q.get("outputTokens") is None for q in model
        ),
        "lateStaleReplies": sum(
            q.get("leaseEvent", {}).get("event") == "late_or_stale" for q in model
        ),
        "currentReplyAccepted": sum(
            bool(q.get("proposalAppliedOrVetoed")) for q in model
        ),
    }


def score(d):
    pairs = []
    rows = d["rows"]
    for j in d["metadata"]["registration"]["rows"]:
        a, b = [
            next(
                q
                for q in rows
                if q["task"] == j["task"] and q["seed"] == j["seed"] and q["mode"] == m
            )
            for m in ["fast", "async"]
        ]
        matched = bool(
            a.get("initialHash")
            and a.get("initialHash") == b.get("initialHash")
            and a.get("utterance") == b.get("utterance")
        )
        pairs.append(
            {
                "task": j["task"],
                "seed": j["seed"],
                "sameInitialRgbAndUtterance": matched,
                "bothSucceeded": matched and a["success"] and b["success"],
                "fast": summary([a]),
                "async": summary([b]),
            }
        )
    return {
        "metadata": d["metadata"],
        "modes": {
            m: summary([q for q in rows if q["mode"] == m]) for m in ["fast", "async"]
        },
        "pairs": pairs,
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    a = p.parse_args()
    out = score(json.loads(a.input.read_text(encoding="utf8")))
    a.output.write_text(json.dumps(out, indent=2), encoding="utf8")
    print(json.dumps(out["modes"], indent=2))


if __name__ == "__main__":
    main()
