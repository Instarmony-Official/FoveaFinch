"""Post-run measurement: raw success, original reward, failures and comparable cost."""

import argparse
import json
import statistics
from pathlib import Path
from compiler_lab.metrics import percentile
from .tickets import decode

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "proof/miniwob-run"


def row_summary(r):
    attempts = r.get("model", [])
    outcome = r.get("result", {})
    return dict(
        task=r["task"],
        seed=r["seed"],
        condition=r["condition"],
        mode=r["mode"],
        status=r["status"],
        reason=r["reason"],
        success=r["rawSuccess"],
        originalReward=outcome.get("finalReward"),
        rawReward=outcome.get("rawFinalReward"),
        officialTimerMs=outcome.get("officialTimerMs"),
        timerMs=outcome.get("timerMs"),
        utterance=r.get("initialUtterance"),
        initialRgbSha256=r.get("initialRgbSha256"),
        activeWallMs=outcome.get("wallMs"),
        wallIncludingSetupMs=r.get("actualElapsedIncludingSetupMs"),
        modelCalls=len(attempts),
        validTicketResponses=sum(
            decode(q["raw"], r["mode"]) is not None for q in attempts
        ),
        firstResponseStructurallyValid=bool(
            attempts and decode(attempts[0]["raw"], r["mode"])
        ),
        inputTokensKnown=sum(q.get("inputTokens") or 0 for q in attempts),
        outputTokensKnown=sum(q.get("outputTokens") or 0 for q in attempts),
        unknownUsage=sum(
            q.get("inputTokens") is None or q.get("outputTokens") is None
            for q in attempts
        ),
        modelWallMs=sum(q.get("elapsedMs", 0) for q in attempts),
        finishReasons=[q.get("finish") for q in attempts],
        ocrMs=r.get("ocrMs", 0),
        primitives=r.get("primitives", 0),
        noops=r.get("noops", 0),
        tickets=len(r.get("history", [])),
        ticketHolds=sum(not h["ok"] for h in r.get("history", []) if "ok" in h),
    )


def aggregate(rows):
    attempted = [r for r in rows if r["status"] != "not_run"]
    terminal = [r for r in attempted if r["rawReward"] is not None]
    successes = [r for r in attempted if r["success"]]
    reasons = {}
    for r in rows:
        k = r["status"] + (": " + r["reason"] if r["reason"] else "")
        reasons[k] = reasons.get(k, 0) + 1
    return dict(
        planned=len(rows),
        attempted=len(attempted),
        terminal=len(terminal),
        success=len(successes),
        rawRewardMeanTerminal=statistics.mean([r["rawReward"] for r in terminal])
        if terminal
        else None,
        originalRewardMeanTerminal=statistics.mean(
            [r["originalReward"] for r in terminal]
        )
        if terminal
        else None,
        calls=sum(r["modelCalls"] for r in attempted),
        structurallyValidResponses=sum(r["validTicketResponses"] for r in attempted),
        structurallyValidFirstResponses=sum(
            r["firstResponseStructurallyValid"] for r in attempted
        ),
        knownInput=sum(r["inputTokensKnown"] for r in attempted),
        knownOutput=sum(r["outputTokensKnown"] for r in attempted),
        unknownUsage=sum(r["unknownUsage"] for r in attempted),
        modelWallMs=sum(r["modelWallMs"] for r in attempted),
        activeWallMs=sum(r["activeWallMs"] or 0 for r in attempted),
        wallIncludingSetupMs=sum(r["wallIncludingSetupMs"] or 0 for r in attempted),
        ocrWallMs=sum(r["ocrMs"] for r in attempted),
        primitives=sum(r["primitives"] for r in attempted),
        polls=sum(r["noops"] for r in attempted),
        successfulWallMs=percentile(
            [r["activeWallMs"] for r in successes if r["activeWallMs"] is not None]
        ),
        ticketHolds=sum(r["ticketHolds"] for r in attempted),
        finishReasons={
            k: sum(r["finishReasons"].count(k) for r in attempted)
            for k in sorted(set(q for r in attempted for q in r["finishReasons"]))
        },
        statuses=reasons,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=OUT / "results.json")
    parser.add_argument("--output", type=Path, default=OUT / "scored.json")
    args = parser.parse_args()
    d = json.loads(args.input.read_text(encoding="utf8"))
    rows = [row_summary(r) for r in d["rows"]]
    groups = {}
    pairs = []
    for condition in ("official", "relaxed"):
        groups[condition] = {}
        for task in d["metadata"]["registration"]["orderedFamilies"]:
            group = [
                r for r in rows if r["condition"] == condition and r["task"] == task
            ]
            groups[condition][task] = {
                m: aggregate([r for r in group if r["mode"] == m])
                for m in ("sparse", "direct")
            }
            for seed in sorted({r["seed"] for r in group}):
                aa = [r for r in group if r["seed"] == seed]
                if len(aa) != 2:
                    continue
                a, b = [
                    next(r for r in aa if r["mode"] == m) for m in ("sparse", "direct")
                ]
                paired = (
                    a["success"]
                    and b["success"]
                    and a["utterance"] == b["utterance"]
                    and a["utterance"] is not None
                )
                pairs.append(
                    {
                        "task": task,
                        "seed": seed,
                        "condition": condition,
                        "bothSuccessfulSameUtterance": paired,
                        "sameUtterance": a["utterance"] == b["utterance"]
                        if a["utterance"] is not None and b["utterance"] is not None
                        else None,
                        "sameInitialRgb": a["initialRgbSha256"] == b["initialRgbSha256"]
                        if a["initialRgbSha256"] is not None
                        and b["initialRgbSha256"] is not None
                        else None,
                        "sparse": a,
                        "direct": b,
                    }
                )
        group = [r for r in rows if r["condition"] == condition]
        groups[condition]["all"] = {
            m: aggregate([r for r in group if r["mode"] == m])
            for m in ("sparse", "direct")
        }
        matched = [
            p
            for p in pairs
            if p["condition"] == condition and p["bothSuccessfulSameUtterance"]
        ]
        groups[condition]["matched"] = {
            "count": len(matched),
            **{
                m: {
                    q: sum(p[m][q] or 0 for p in matched)
                    for q in (
                        "activeWallMs",
                        "modelCalls",
                        "inputTokensKnown",
                        "outputTokensKnown",
                        "unknownUsage",
                        "ocrMs",
                        "primitives",
                    )
                }
                for m in ("sparse", "direct")
            },
        }
    result = {"metadata": d["metadata"], "groups": groups, "pairs": pairs, "rows": rows}
    args.output.write_text(json.dumps(result, indent=2), encoding="utf8")
    print(
        json.dumps(
            {
                c: {"all": groups[c]["all"], "matched": groups[c]["matched"]}
                for c in groups
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
