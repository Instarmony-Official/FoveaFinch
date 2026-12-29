"""Postprocess measured spreadsheet results; retain all failed and absent attempts."""

import argparse
import json
import math
from pathlib import Path


def stats(a):
    if not a:
        return None
    b = sorted(a)
    return {
        "n": len(a),
        "p50": round(b[max(0, math.ceil(len(b) * 0.5) - 1)], 3),
        "p95": round(b[max(0, math.ceil(len(b) * 0.95) - 1)], 3),
        "max": round(b[-1], 3),
        "mean": round(sum(a) / len(a), 3),
    }


def summary(rs):
    a = [r for r in rs if r["status"] == "attempted"]
    mods = [r for r in a if r.get("modelResponse") is not None]
    responses = [r["modelResponse"] for r in mods]
    return {
        "planned": len(rs),
        "attempted": sum(r["status"] != "not_run" for r in rs),
        "attemptErrors": sum(r["status"] == "attempted_error" for r in rs),
        "success": sum(r.get("success", False) for r in rs),
        "semanticExact": sum(r.get("semanticExact", False) for r in a),
        "actualValueMatch": sum(r.get("valueMatch", False) for r in a),
        "expectedExecutable": sum(r.get("expectedDecision") == "execute" for r in a),
        "executableSuccess": sum(
            r.get("success") and r.get("expectedDecision") == "execute" for r in a
        ),
        "expectedHold": sum(
            r.get("expectedDecision") in ("clarify", "reject") for r in a
        ),
        "holdSuccess": sum(
            r.get("success") and r.get("expectedDecision") in ("clarify", "reject")
            for r in a
        ),
        "fastCovered": sum(r.get("fastPlan") is not None for r in a),
        "inappropriateRows": sum(r.get("inappropriateInput", False) for r in a),
        "executorErrors": sum(bool(r.get("executorError")) for r in a),
        "sourceUnchanged": sum(bool(r.get("sourceUnchanged")) for r in a),
        "actualInputEvents": sum(len(r["actualTrace"]) for r in a),
        "verifiedFormulaEdits": sum(
            sum(bool(e["ok"]) for e in r["history"]) for r in a
        ),
        "modelCalls": len(responses),
        "modelSemanticExact": sum(
            r.get("actualModelSemanticExact", False) for r in mods
        ),
        "inputTokens": sum(r.get("inputTokens") or 0 for r in responses),
        "outputTokens": sum(r.get("outputTokens") or 0 for r in responses),
        "reasoningTokensReported": sum(
            r.get("usage", {})
            .get("completion_tokens_details", {})
            .get("reasoning_tokens")
            or 0
            for r in responses
        ),
        "reasoningTokensMissing": sum(
            r.get("usage", {})
            .get("completion_tokens_details", {})
            .get("reasoning_tokens")
            is None
            for r in responses
        ),
        "unknownUsage": sum(
            r.get("inputTokens") is None or r.get("outputTokens") is None
            for r in responses
        ),
        "actualTaskWallMs": sum(r["actualTaskWallMs"] for r in a),
        "setupMs": sum(r["setupMs"] for r in a),
        "actualModelWallMs": sum(r["elapsedMs"] for r in responses),
        "taskWall": stats([r["actualTaskWallMs"] for r in a]),
        "firstInput": stats(
            [r["firstInputMs"] for r in a if r["firstInputMs"] is not None]
        ),
        "noInput": sum(r["firstInputMs"] is None for r in a),
        "pixelRead": stats([r["readMs"] for r in a]),
    }


def score(d):
    rows = d["rows"]
    modes = sorted(set(r["mode"] for r in rows))
    cases = []
    for task in sorted(set(r["id"] for r in rows)):
        group = [r for r in rows if r["id"] == task]
        same = (
            len(group) == len(modes)
            and len({r.get("sourceRgbShaAtStart") for r in group}) == 1
            and all(r.get("sourceRgbShaAtStart") for r in group)
        )
        cases.append(
            {
                "id": task,
                "sameActualSource": same,
                "modes": {
                    r["mode"]: {
                        "status": r["status"],
                        "success": r.get("success", False),
                        "route": r.get("route"),
                        "actualValues": r.get("actualVisibleValues"),
                        "summary": summary([r]),
                    }
                    for r in group
                },
            }
        )
    matched = {
        c["id"]
        for c in cases
        if c["sameActualSource"]
        and all(c["modes"].get(m, {}).get("success") for m in ("always", "selective"))
    }
    return {
        "metadata": {k: v for k, v in d.items() if k != "rows"},
        "modes": {m: summary([r for r in rows if r["mode"] == m]) for m in modes},
        "cases": cases,
        "highMatchedSuccessfulIds": sorted(matched),
        "highMatchedSuccessful": {
            m: summary([r for r in rows if r["mode"] == m and r["id"] in matched])
            for m in modes
            if m in ("always", "selective")
        },
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    d = score(json.loads(a.input.read_text(encoding="utf8")))
    a.output.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf8")
    print(json.dumps(d["modes"], indent=2))
