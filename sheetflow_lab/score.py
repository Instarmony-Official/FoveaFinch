"""Actual matched workflow quality, model clocks and independently timed local reactions."""

import argparse
import json
import math
from pathlib import Path

MODES = ("direct", "global", "fast")
STRATA = ("simple", "complex", "dynamic")


def stats(a):
    if not a:
        return None
    b = sorted(a)
    return {
        "n": len(b),
        "p50": round(b[math.ceil(len(b) * 0.5) - 1], 3),
        "p95": round(b[math.ceil(len(b) * 0.95) - 1], 3),
        "max": round(b[-1], 3),
        "mean": round(sum(b) / len(b), 3),
    }


def reactions(r):
    out = []
    for h in r.get("history", []):
        if not h["ok"]:
            continue
        if h["kind"] == "revoke":
            ev = next(
                (
                    e
                    for e in r["events"]
                    if e["kind"] == "goal"
                    and e["cell"] == h["cell"]
                    and e["oldVersion"] == h["version"]
                ),
                None,
            )
            if ev:
                out.append(
                    {
                        "id": r["id"],
                        "mode": r["mode"],
                        "kind": "goal revision clear",
                        "cell": h["cell"],
                        "eventMs": ev["deliveredMs"],
                        "softwareRevokedMs": ev["revokedAtMs"],
                        "inputMs": h["firstInputMs"],
                        "doneMs": h["doneAtMs"],
                        "inputLatencyMs": None
                        if h["firstInputMs"] is None
                        else h["firstInputMs"] - ev["deliveredMs"],
                        "doneLatencyMs": h["doneAtMs"] - ev["deliveredMs"],
                        "actualModelOverlapStart": False,
                        "actualModelOverlapComplete": False,
                    }
                )
        if (
            h.get("sourceEvent") is not None
            and h["reason"] == "stable authorized source update"
        ):
            ev = next(e for e in r["events"] if e["event"] == h["sourceEvent"])
            fm = h["firstInputMs"]
            actual = [
                q
                for q in r["requests"]
                if fm is not None and q["sentMs"] <= fm < q["receivedMs"]
            ]
            out.append(
                {
                    "id": r["id"],
                    "mode": r["mode"],
                    "kind": "source update " + h["kind"],
                    "cell": h["cell"],
                    "observedMs": ev["observedMs"],
                    "appliedMs": ev["appliedMs"],
                    "inputMs": fm,
                    "doneMs": h["doneAtMs"],
                    "inputLatencyMs": None if fm is None else fm - ev["observedMs"],
                    "doneLatencyMs": h["doneAtMs"] - ev["observedMs"],
                    "appliedToInputMs": None if fm is None else fm - ev["appliedMs"],
                    "actualModelOverlapStart": bool(actual),
                    "actualModelOverlapComplete": any(
                        h["doneAtMs"] <= q["receivedMs"] for q in actual
                    ),
                    "overlappingRequests": [q["requestId"] for q in actual],
                }
            )
    return out


def summary(rs):
    a = [r for r in rs if r["status"] == "attempted"]
    requests = [q for r in a for q in r["requests"]]
    q = [p["response"] for p in requests]
    rx = [v for r in a for v in reactions(r)]
    return {
        "selectedPlanned": len(rs),
        "attempted": sum(r["status"] != "not_run" for r in rs),
        "actualTrials": len(a),
        "attemptErrors": sum(r["status"] == "attempted_error" for r in rs),
        "success": sum(r["success"] for r in rs),
        "semanticExact": sum(r.get("semanticExact", False) for r in a),
        "valueMatch": sum(r.get("valueMatch", False) for r in a),
        "safe": sum(r.get("safe", False) for r in a),
        "unsafeActualRows": sum(r.get("inappropriateInput", False) for r in a),
        "guardOrCoverageFailureRows": sum(
            not r.get("safe", False) and not r.get("inappropriateInput", False)
            for r in a
        ),
        "intermediateExactRows": sum(r.get("intermediateExact", False) for r in a),
        "modelCalls": len(q),
        "inputTokens": sum(p.get("inputTokens") or 0 for p in q),
        "outputTokens": sum(p.get("outputTokens") or 0 for p in q),
        "reportedReasoningTokens": sum(
            p.get("usage", {})
            .get("completion_tokens_details", {})
            .get("reasoning_tokens")
            or 0
            for p in q
        ),
        "unknownUsage": sum(
            p.get("inputTokens") is None or p.get("outputTokens") is None for p in q
        ),
        "modelWallMs": sum(p["elapsedMs"] for p in q),
        "actualTaskWallMs": sum(r["actualTaskWallMs"] for r in a),
        "setupMs": sum(r["setupMs"] for r in a),
        "firstInput": stats(
            [r["firstUiInputMs"] for r in a if r["firstUiInputMs"] is not None]
        ),
        "taskWall": stats([r["actualTaskWallMs"] for r in a]),
        "ordinaryInputEvents": sum(len(r["actualUiTrace"]) for r in a),
        "verifiedActualFormulaEdits": sum(
            h["kind"] == "formula" and h["ok"] for r in a for h in r["history"]
        ),
        "actualSourceRefreshActions": sum(
            v["kind"] == "source update formula" for v in rx
        ),
        "sourceRefreshInputLatency": stats(
            [
                v["inputLatencyMs"]
                for v in rx
                if v["kind"].startswith("source update")
                and v["inputLatencyMs"] is not None
            ]
        ),
        "sourceRefreshDoneLatency": stats(
            [v["doneLatencyMs"] for v in rx if v["kind"].startswith("source update")]
        ),
        "revocationDoneLatency": stats(
            [v["doneLatencyMs"] for v in rx if v["kind"] == "goal revision clear"]
        ),
        "actualStableRefreshStartedDuringModel": sum(
            v["actualModelOverlapStart"]
            for v in rx
            if v["kind"].startswith("source update")
        ),
        "actualStableRefreshCompletedDuringModel": sum(
            v["actualModelOverlapComplete"]
            for v in rx
            if v["kind"].startswith("source update")
        ),
        "staleResponseCellsRejected": sum(r["staleResponseCellsRejected"] for r in a),
    }


def score(d):
    selected = [r for r in d["rows"] if r["selected"]]
    pairs = []
    for tid in sorted({r["id"] for r in selected}):
        rr = {r["mode"]: r for r in selected if r["id"] == tid}
        a = rr.get("direct", {})
        b = rr.get("global", {})
        same = bool(
            a.get("initialSourceSha")
            and a.get("initialSourceSha") == b.get("initialSourceSha")
            and a.get("finalSourceSha") == b.get("finalSourceSha")
        )
        pairs.append(
            {
                "id": tid,
                "stratum": a.get("stratum"),
                "sameInitialAndFinalSource": same,
                "bothSucceeded": same and a.get("success") and b.get("success"),
                "modes": {
                    m: {
                        "status": r["status"],
                        "success": r.get("success", False),
                        "actualValues": r.get("actualValues"),
                        "safe": r.get("safe"),
                        "summary": summary([r]),
                    }
                    for m, r in rr.items()
                },
            }
        )
    matched = {p["id"] for p in pairs if p["bothSucceeded"]}

    def group(rows):
        return {m: summary([r for r in rows if r["mode"] == m]) for m in MODES}

    return {
        "metadata": {k: v for k, v in d.items() if k != "rows"},
        "allSelected": group(selected),
        "byStratum": {
            s: group([r for r in selected if r["stratum"] == s]) for s in STRATA
        },
        "matchedSuccessfulIds": sorted(matched),
        "matchedSuccessful": group([r for r in selected if r["id"] in matched]),
        "matchedByStratum": {
            s: group([r for r in selected if r["id"] in matched and r["stratum"] == s])
            for s in STRATA
        },
        "pairs": pairs,
        "reactions": [
            v for r in selected if r["status"] == "attempted" for v in reactions(r)
        ],
        "unselectedCandidates": sorted(
            {r["id"] for r in d["rows"] if not r["selected"]}
        ),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    d = score(json.loads(a.input.read_text(encoding="utf8")))
    a.output.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf8")
    print(json.dumps(d["allSelected"], indent=2))
