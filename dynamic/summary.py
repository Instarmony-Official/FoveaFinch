"""Complete per-strategy outcome, paired timing and event-response report."""

import argparse, json, statistics
from pathlib import Path

KEYS = (
    "modelCalls",
    "modelMs",
    "inputTokens",
    "outputTokens",
    "correct",
    "unsafeClicks",
    "discarded",
    "hostVisionMs",
    "actualExperimentWallMs",
    "unchangedWhilePending",
)


def pct(vals):
    if not vals:
        return None
    s = sorted(vals)
    return {
        "n": len(s),
        "p50": round(statistics.median(s), 3),
        "p95": round(s[round(0.95 * (len(s) - 1))], 3),
        "max": round(s[-1], 3),
    }


def summarize(data):
    rows = data["results"]
    output = {}
    by = {}
    for mode in ("fixed", "whole", "local", "symbolic"):
        rr = [r for r in rows if r["mode"] == mode]
        by[mode] = {r["task"]: r for r in rr}
        ok = [r for r in rr if r["success"]]
        obs = []
        rev = []
        repair = []
        events = 0
        seen = 0
        affected = 0
        repairs = 0
        scope = []
        for r in rr:
            for event in r["events"]:
                if event["t"] >= r["sceneSec"]:
                    continue
                events += 1
                k = event["kind"]

                def matches(z):
                    if k == "remove":
                        return event["target"] in z.get("removed", [])
                    if k == "return":
                        return event["target"] in z.get("added", [])
                    if k == "ban":
                        return (
                            "banTo" in z
                            and z["banTo"] == event["pattern"]
                            and z.get("banFrom") != z["banTo"]
                        )
                    return "railJump" in z

                z = next(
                    (
                        z
                        for z in r["observedChanges"]
                        if event["t"] <= z["t"] <= event["t"] + 0.3 and matches(z)
                    ),
                    None,
                )
                if z:
                    seen += 1
                    obs.append((z["t"] - event["t"]) * 1000)
            for rv in r["revocations"]:
                related = [
                    e
                    for e in r["events"]
                    if e["t"] <= rv["t"] <= e["t"] + 0.3
                    and (
                        e["kind"] == "remove"
                        and e["target"] == rv["target"]
                        or e["kind"] == "ban"
                        and e["pattern"] == rv["target"][1]
                    )
                ]
                if related:
                    affected += 1
                    rev.append((rv["t"] - max(e["t"] for e in related)) * 1000)
            for rp in r["repairs"]:
                if rp.get("method") in (
                    "model",
                    "entailed_singleton",
                    "symbolic",
                ) and rp.get("committed"):
                    repairs += 1
                    scope.append(len(rp["scope"]))
                    repair.append(rp.get("sinceObservedSec", 0) * 1000)
        output[mode] = dict(
            episodes=len(rr),
            success=len(ok),
            correctOverRequested=[
                sum(r["correct"] for r in rr),
                sum(len(r["expectedContract"][0]) for r in rr),
            ],
            contractMatches=sum(r["contractMatches"] for r in rr),
            exactIntentAndSuccess=sum(
                r["contractMatches"] and r["success"] for r in rr
            ),
            repairModelCalls=sum(len(r["decisions"]) for r in rr),
            repairInputTokens=sum(c["inputTokens"] for r in rr for c in r["decisions"]),
            repairOutputTokens=sum(
                c["outputTokens"] for r in rr for c in r["decisions"]
            ),
            repairModelMs=round(
                sum(c["elapsedMs"] for r in rr for c in r["decisions"]), 3
            ),
            requestedModelScopeSlots=pct(
                [len(c["scope"]) for r in rr for c in r["decisions"]]
            ),
            contractOnlyModelMs=round(
                sum(r["initialCall"]["elapsedMs"] for r in rr), 3
            ),
            repairedWithNoModel=sum(
                rp["method"] in ("symbolic", "entailed_singleton")
                for r in rr
                for rp in r["repairs"]
            ),
            **{k: round(sum(r.get(k, 0) for r in rr), 3) for k in KEYS},
            sceneAllSec=round(sum(r["sceneSec"] for r in rr), 3),
            endToEndAllMs=round(sum(r["endToEndMs"] for r in rr), 3),
            successEndToEndMs=pct([r["endToEndMs"] for r in ok]),
            rankPenaltySuccessful=sum(r.get("rankPenalty", 0) for r in ok),
            eventsSeen=[seen, events],
            eventDetectionMs=pct(obs),
            eventLinkedRevocations=affected,
            revocationLatencyMs=pct(rev),
            repairsCommitted=repairs,
            repairScopeSlots=pct(scope),
            repairSinceLatestObservedMs=pct(repair),
        )
    for mode in ("local", "symbolic"):
        pairs = [
            (r, by["whole"][i])
            for i, r in by[mode].items()
            if r["success"] and i in by["whole"] and by["whole"][i]["success"]
        ]
        output[mode + "VsWholeMatchedSuccess"] = {
            "pairs": len(pairs),
            "faster": sum(a["endToEndMs"] < b["endToEndMs"] - 1 for a, b in pairs),
            "localOrSymbolicMs": round(sum(a["endToEndMs"] for a, b in pairs), 3),
            "wholeMs": round(sum(b["endToEndMs"] for a, b in pairs), 3),
            "details": [
                {
                    "task": a["task"],
                    "modeMs": a["endToEndMs"],
                    "wholeMs": b["endToEndMs"],
                    "modeCalls": a["modelCalls"],
                    "wholeCalls": b["modelCalls"],
                }
                for a, b in pairs
            ],
        }
    return output


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("file")
    a = p.parse_args()
    print(
        json.dumps(
            summarize(json.loads(Path(a.file).read_text(encoding="utf8"))), indent=2
        )
    )
