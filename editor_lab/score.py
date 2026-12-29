"""Analyze the actual editor diagnostic and optional real-model followup."""

import argparse, json
from pathlib import Path
from compiler_lab.metrics import percentile


def summarize(rows):
    attempted = [r for r in rows if r["status"] != "not_run"]
    actual = [r for r in attempted if r.get("actualUiTrace") is not None]
    models = [q for r in actual for q in r.get("model", [])]
    macros = [q for r in actual for q in r.get("macroHistory", [])]
    return {
        "planned": len(rows),
        "attempted": len(attempted),
        "errors": sum(r["status"] == "attempted_error" for r in attempted),
        "success": sum(r["success"] for r in attempted),
        "visibleMatches": sum(bool(r.get("visibleMatched")) for r in actual),
        "downloadExact": sum(
            bool(r.get("download") and r["download"].get("exact")) for r in actual
        ),
        "actualTaskWallMs": sum(r["actualTaskWallMs"] for r in actual),
        "setupMs": sum(r["setupMs"] for r in actual),
        "firstUiMs": percentile(
            [r["firstUiInputMs"] for r in actual if r.get("firstUiInputMs") is not None]
        ),
        "noUiInput": sum(r.get("firstUiInputMs") is None for r in actual),
        "taskWall": percentile([r["actualTaskWallMs"] for r in actual]),
        "uiEvents": sum(len(r["actualUiTrace"]) for r in actual),
        "macros": len(macros),
        "macroSuccess": sum(bool(q["ok"]) for q in macros),
        "executorOrSaveError": sum(
            bool(r.get("error"))
            or r["reason"] == "executor hold"
            or r["reason"] == "actual executor hold"
            for r in actual
        ),
        "stoppedNoLocalImprovement": sum(
            r["reason"] == "no locally improving primitive" for r in actual
        ),
        "modelCalls": len(models),
        "knownInputTokens": sum(q.get("inputTokens") or 0 for q in models),
        "knownOutputTokens": sum(q.get("outputTokens") or 0 for q in models),
        "unknownUsage": sum(
            q.get("inputTokens") is None or q.get("outputTokens") is None
            for q in models
        ),
        "modelWallMs": sum(q.get("elapsedMs", 0) for q in models),
        "modelLegalResponses": sum(bool(q.get("typedLegal")) for q in models),
    }


def score(d):
    rows = d["rows"]
    modes = sorted(set(r["mode"] for r in rows))
    pairs = []
    for task in sorted(set(r["id"] for r in rows)):
        rr = [r for r in rows if r["id"] == task]
        matched = bool(
            len(rr) == len(modes)
            and all(
                r.get("initialRgbSha")
                and (r.get("targetRgbSha") or r.get("referenceRgbSha"))
                for r in rr
            )
            and len({r.get("initialRgbSha") for r in rr}) == 1
            and len({r.get("targetRgbSha") or r.get("referenceRgbSha") for r in rr})
            == 1
        )
        pairs.append(
            {
                "id": task,
                "identicalSourceAndReference": matched,
                "allSucceeded": matched and all(r["success"] for r in rr),
                "modes": {
                    r["mode"]: {
                        "status": r["status"],
                        "success": r["success"],
                        "reason": r["reason"],
                        "visibleDistance": r.get("visibleDistance"),
                        "summary": summarize([r]),
                    }
                    for r in rr
                },
            }
        )
    return {
        "metadata": {k: v for k, v in d.items() if k != "rows"},
        "modes": {m: summarize([r for r in rows if r["mode"] == m]) for m in modes},
        "pairs": pairs,
        "matchedSuccessful": {
            m: summarize(
                [
                    r
                    for r in rows
                    if r["mode"] == m
                    and r["id"] in {p["id"] for p in pairs if p["allSucceeded"]}
                ]
            )
            for m in modes
        },
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    a = p.parse_args()
    d = score(json.loads(a.input.read_text(encoding="utf8")))
    a.output.write_text(json.dumps(d, indent=2), encoding="utf8")
    print(json.dumps(d["modes"], indent=2))


if __name__ == "__main__":
    main()
