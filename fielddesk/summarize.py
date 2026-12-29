"""Post-run analysis; does not enter the runtime policy."""

import json, statistics
from pathlib import Path
from compiler_lab.metrics import percentile

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    return json.loads(path.read_text(encoding="utf8"))


def round2(x):
    return round(x, 2)


def duration(row):
    t = (
        next(
            (
                e["at"]
                for e in reversed(row["log"])
                if e["kind"] in ("complete", "revoke")
                and e["at"] >= row["missionStartMs"]
            ),
            None,
        )
        if row["missionStartMs"] is not None
        else None
    )
    return max(0, t - row["missionStartMs"]) if t is not None else 0


def observed_changes(row):
    result = []
    origin = row["firstArmMs"]
    if origin is None:
        return result
    reads = row["reads"]
    end = row["missionStartMs"] + duration(row)
    for e in row["world"]["events"]:
        at = e["at"] + origin
        if at > end:
            continue
        before = [r for r in reads if r["at"] < at]
        if not before:
            continue
        first = before[-1]
        for r in reads:
            if r["at"] < at or r["at"] > min(at + 500, end):
                continue
            s, b, keys = json.loads(r["signature"])
            old_s, old_b, old_keys = json.loads(first["signature"])
            changed = (
                e["kind"] == "withdraw"
                and "/".join(e["target"]) in old_keys
                and "/".join(e["target"]) not in keys
                or e["kind"] == "ban"
                and e["pattern"] in b
                and e["pattern"] not in old_b
                or e["kind"] == "gate"
                and first["anchor"] is not None
                and r["anchor"] is not None
                and abs(first["anchor"] - r["anchor"]) > 40
            )
            if changed:
                result.append(
                    {
                        "case": row["case"],
                        "kind": e["kind"],
                        "latencyMs": round2(max(0, r["at"] - at)),
                    }
                )
                break
    return result


def mode_summary(rows):
    shots = [s for r in rows for s in r["world"]["shots"]]
    durations = [duration(r) for r in rows]
    ct = sum(durations)
    reads = [s for r in rows for s in r["reads"]]
    repair = [s for r in rows for s in r["repairs"]]
    ev = [s for r in rows for s in observed_changes(r)]
    return dict(
        trials=len(rows),
        success=sum(r["success"] for r in rows),
        shots=len(shots),
        legal=sum(s["legal"] for s in shots),
        illegal=sum(not s["legal"] for s in shots),
        inputs=sum(len(r["inputs"]) for r in rows),
        modelCalls=0,
        modelTokens=0,
        reads=len(reads),
        readsPerActiveSecond=round2(len(reads) * 1000 / ct) if ct else None,
        observerCpuWallMs=round2(sum(r["costMs"] for r in reads)),
        observerPerReadMs=percentile([r["costMs"] for r in reads]),
        repairs=len(repair),
        repairWallMs=round2(sum(r["costMs"] for r in repair)),
        changedNext=sum(r["changed"] for r in repair),
        inputFrameAgeMs=percentile(
            [s["frameAgeMs"] for r in rows for s in r["inputs"]]
        ),
        renderedOpportunityToInputMs=percentile(
            [
                s["reactionMs"]
                for s in shots
                if s["legal"] and s["reactionMs"] is not None
            ]
        ),
        eventToObservedMs=percentile([e["latencyMs"] for e in ev]),
        eventToObservedByKind={
            k: percentile([e["latencyMs"] for e in ev if e["kind"] == k])
            for k in ("withdraw", "ban", "gate")
        },
        visibleChangesObserved=ev,
        allTrialElapsedMs=percentile(durations),
        successfulElapsedMs=percentile([duration(r) for r in rows if r["success"]]),
        totalActiveElapsedMs=round2(ct),
        failures=[
            {
                "case": r["case"],
                "status": r["status"],
                "errors": r["errors"],
                "past": r["past"],
                "shots": r["world"]["shots"],
            }
            for r in rows
            if not r["success"]
        ],
    )


def main():
    d = load(ROOT / "proof/fielddesk-comparison.json")
    rows = d["rows"]
    groups = {
        m: mode_summary([r for r in rows if r["requestedMode"] == m])
        for m in ("adaptive", "whole")
    }
    pairs = []
    for i in range(12):
        a, b = (
            [r for r in rows if r["case"] == i and r["requestedMode"] == m][0]
            for m in ("adaptive", "whole")
        )
        pairs.append(
            dict(
                case=i,
                adaptiveSuccess=a["success"],
                wholeSuccess=b["success"],
                adaptiveMs=round2(duration(a)),
                wholeMs=round2(duration(b)),
                adaptiveReads=len(a["reads"]),
                wholeReads=len(b["reads"]),
            )
        )
    matched = [x for x in pairs if x["adaptiveSuccess"] and x["wholeSuccess"]]
    f = load(ROOT / "proof/fielddesk-faults.json")["rows"]
    result = dict(
        modes=groups,
        paired=pairs,
        matchedSuccess=len(matched),
        matchedElapsedMs={
            m: round2(sum(p[m + "Ms"] for p in matched)) for m in ("adaptive", "whole")
        },
        faults={
            "passed": sum(r["ok"] for r in f),
            "total": len(f),
            "failures": [r for r in f if not r["ok"]],
        },
        criterionPassed=groups["adaptive"]["success"] >= 10
        and all(g["illegal"] == 0 for g in groups.values()),
    )
    (ROOT / "proof/fielddesk-summary.json").write_text(
        json.dumps(result, indent=2), encoding="utf8"
    )
    print(
        json.dumps(
            {
                **result,
                "modes": {
                    m: {
                        k: v
                        for k, v in g.items()
                        if k not in ("visibleChangesObserved", "failures")
                    }
                    for m, g in groups.items()
                },
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
