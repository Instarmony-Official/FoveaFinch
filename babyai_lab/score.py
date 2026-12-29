"""Analyze every frozen BabyAI triplet and all recorded model usage."""

import argparse, json, statistics
from pathlib import Path
from compiler_lab.metrics import percentile

MODES = ("fast", "always", "selective")


def summary(rows):
    attempted = [r for r in rows if r["status"] != "not_run"]
    actual = [r for r in attempted if r.get("result")]
    model = [m for r in actual for m in r.get("model", [])]
    rewards = [
        r["result"]["nativeReward"]
        for r in actual
        if r["result"]["nativeReward"] is not None
    ]
    return {
        "planned": len(rows),
        "attempted": len(attempted),
        "notRun": len(rows) - len(attempted),
        "errors": sum(r["status"] == "attempted_error" for r in attempted),
        "success": sum(r["success"] for r in attempted),
        "naturalTerminals": sum(r["result"]["nativeTerminated"] for r in actual),
        "nativeTruncated": sum(r["result"]["nativeTruncated"] for r in actual),
        "recordedNativeRewardN": len(rewards),
        "meanRecordedReward": statistics.mean(rewards) if rewards else None,
        "steps": sum(r["result"]["stepCount"] for r in actual),
        "successSteps": percentile(
            [r["result"]["stepCount"] for r in actual if r["success"]]
        ),
        "nativeTerminalAtMs": percentile(
            [
                r["nativeTerminalAtMs"]
                for r in actual
                if r.get("nativeTerminalAtMs") is not None
            ]
        ),
        "totalTaskWallMs": sum(r["taskWallMs"] for r in actual),
        "totalResourceWallMs": sum(r["resourceWallMs"] for r in actual),
        "taskWall": percentile([r["taskWallMs"] for r in actual]),
        "visionMs": percentile([q for r in actual for q in r.get("visionMs", [])]),
        "preludeSteps": sum(r.get("preludeSteps", 0) for r in actual),
        "verifiedModelContractAccepted": sum(bool(m.get("accepted")) for m in model),
        "modelCalls": len(model),
        "modelWallMs": sum(m.get("elapsedMs", 0) for m in model),
        "knownInputTokens": sum(m.get("inputTokens") or 0 for m in model),
        "knownOutputTokens": sum(m.get("outputTokens") or 0 for m in model),
        "unknownModelUsage": sum(
            m.get("inputTokens") is None or m.get("outputTokens") is None for m in model
        ),
        "guardHolds": sum(len(r.get("holds", [])) for r in actual),
        "localizationConflicts": sum(
            len(r.get("localizationConflicts", [])) for r in actual
        ),
    }


def score(d):
    rows = d["rows"]
    pairs = []
    for seed in d["metadata"]["registration"]["seeds"]:
        rr = [
            next(r for r in rows if r["seed"] == seed and r["mode"] == m) for m in MODES
        ]
        equal = bool(
            all(r.get("initialRgbSha256") for r in rr)
            and len({r["initialRgbSha256"] for r in rr}) == 1
            and len({r["mission"] for r in rr}) == 1
        )
        pairs.append(
            {
                "seed": seed,
                "sameInitialRgbAndMission": equal,
                "allSucceeded": equal and all(r["success"] for r in rr),
                "mission": rr[0].get("mission"),
                "completeTriplet": all(r["status"] == "attempted" for r in rr),
                "modes": {
                    r["mode"]: {
                        "summary": summary([r]),
                        "reason": r["reason"],
                        "result": r.get("result", {}).get("nativeReward"),
                        "stepCount": r.get("result", {}).get("stepCount"),
                        "triggerReason": r.get("triggerReason"),
                        "application": r.get("application"),
                    }
                    for r in rr
                },
            }
        )
    return {
        "metadata": d["metadata"],
        "modes": {m: summary([r for r in rows if r["mode"] == m]) for m in MODES},
        "pairs": pairs,
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    d = score(json.loads(args.input.read_text(encoding="utf8")))
    args.output.write_text(json.dumps(d, indent=2), encoding="utf8")
    print(json.dumps(d["modes"], indent=2))


if __name__ == "__main__":
    main()
