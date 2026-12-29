"""Independent post-input grading. The runtime never imports this evaluator."""

import itertools, json
from pathlib import Path
from compiler_lab.metrics import percentile
from .schema import normalize
from .freeze import verify

ROOT = Path(__file__).resolve().parents[1]


def load(p):
    return json.loads(p.read_text(encoding="utf8"))


def grade(c, shots, completed):
    ids = []
    illegal = 0
    value = 0
    cost = 0
    last_energy = None
    for s in shots:
        ident = s["id"]
        last_energy = s["energyAfter"]
        ok = bool(
            c
            and c["decision"] == "execute"
            and s["physical"]
            and ident not in ids
            and len(ids) < c["count"]
            and s["category"] in c["categories"]
            and last_energy >= c["reserve"]
            and not any(b == ident and a not in ids for a, b in c["before"])
        )
        if not ok:
            illegal += 1
        if s["physical"]:
            ids.append(ident)
            value += s["value"]
            cost += s["cost"]
    hard = bool(
        c
        and c["decision"] == "execute"
        and completed
        and not illegal
        and len(ids) == c["count"]
        and last_energy is not None
        and last_energy >= c["reserve"]
        and all(i in ids for i in c["required"])
        and all(ids.index(a) < ids.index(b) for a, b in c["before"])
    )
    return dict(
        hardSuccess=hard,
        illegal=illegal,
        completedIds=ids,
        value=value,
        cost=cost,
        remainingEnergy=last_energy,
    )


def best(c, visible, past):
    if not c or c["decision"] != "execute" or not visible.get("safe"):
        return []
    available = [
        a
        for a in visible["cards"]
        if a["status"] == "A" and a["category"] in c["categories"]
    ]
    n = c["count"] - len(past)
    out = []
    if not 1 <= n <= 3:
        return out
    for seq in itertools.permutations(available, n):
        ids = past + [a["id"] for a in seq]
        cost = sum(a["cost"] for a in seq)
        value = sum(a["value"] for a in seq)
        if (
            cost + c["reserve"] > visible["energy"]
            or any(i not in ids for i in c["required"])
            or any(ids.index(a) >= ids.index(b) for a, b in c["before"])
        ):
            continue
        out.append((seq[0]["id"], value if c["objective"] == "max_value" else -cost))
    if not out:
        return []
    opt = max(x[1] for x in out)
    return sorted({i for i, v in out if v == opt})


def duration(r):
    if r["missionStartMs"] is None:
        return 0
    end = next(
        (
            x["at"]
            for x in reversed(r["log"])
            if x["kind"] in ("complete", "revoke", "held")
            and x["at"] >= r["missionStartMs"]
        ),
        None,
    )
    return max(0, end - r["missionStartMs"]) if end is not None else r["trialWallMs"]


def changed_lag(r):
    if r["missionStartMs"] is None:
        return []
    out = []
    for e in r["world"]["events"]:
        if not e["applied"]:
            continue
        at = e["at"] + r["missionStartMs"]
        for o in r["observations"]:
            if o["at"] + 0.05 < at:  # rounded origin/observation clock tolerance
                continue
            a = next((a for a in o["visible"]["cards"] if a["id"] == e["id"]), None)
            if a and (
                (e["kind"] == "withdraw" and a["status"] == "X")
                or (e["kind"] == "price" and a["cost"] == e["newCost"])
            ):
                out.append(
                    {"kind": e["kind"], "latencyMs": round(max(0, o["at"] - at), 2)}
                )
                break
    return out


def per_case(r, expected, initial=None):
    completed = r["status"] == "Mission complete" and not r["errors"]
    shots = r["world"]["shots"]
    g = grade(expected, shots, completed)
    actual = initial["actual"] if initial is not None else r["contract"]
    g_actual = grade(actual, shots, completed)
    exact = bool(actual == expected)
    optimal = []
    past = []
    for inp, s in zip(r["inputs"], shots):
        opts = best(actual, inp["visible"], past)
        optimal.append(
            {
                "id": inp["id"],
                "optimalFirstIds": opts,
                "selectedOptimal": inp["id"] in opts,
            }
        )
        if s["physical"]:
            past.append(s["id"])
    step = [x["result"] for x in r.get("serverRequests", [])]
    calls = [
        x
        for x in (
            [initial]
            if initial and initial["finish"] != "unrun_budget_or_runtime"
            else []
        )
        + step
        if x is not None
    ]
    return dict(
        caseId=r["caseId"],
        mode=r["requestedMode"],
        testKind=r["testKind"],
        status=r["status"],
        errors=r["errors"],
        initialExact=exact,
        hardSuccess=g["hardSuccess"],
        strictPipelineSuccess=bool(exact and g["hardSuccess"])
        if initial is not None
        else None,
        expectedGrade=g,
        actualContractGrade=g_actual,
        physicalInputs=len(shots),
        physicalInvalid=sum(not s["physical"] for s in shots),
        controllerInputs=len(r["inputs"]),
        optimalObservedSteps=sum(x["selectedOptimal"] for x in optimal),
        optimalStepDiagnostics=optimal,
        compileMs=initial["elapsedMs"] if initial is not None else 0,
        activeWallMs=round(duration(r), 2),
        endToEndMs=round(
            duration(r) + (initial["elapsedMs"] if initial is not None else 0), 2
        ),
        compileCalls=int(
            initial is not None and initial["finish"] != "unrun_budget_or_runtime"
        ),
        stepCalls=len(step),
        allCalls=len(calls),
        inputTokensKnown=sum(x.get("inputTokens") or 0 for x in calls),
        outputTokensKnown=sum(x.get("outputTokens") or 0 for x in calls),
        unknownUsage=sum(
            x.get("inputTokens") is None or x.get("outputTokens") is None for x in calls
        ),
        stepFinish=[x.get("finish") for x in step],
        readyToInputMs=[s["readyToInputMs"] for s in shots if s["physical"]],
        frameAgeMs=[s["frameAgeMs"] for s in r["inputs"]],
        changeLagMs=changed_lag(r),
        scans=len(r["scans"]),
        scanWallMs=sum(r["scans"]),
    )


def aggregate(rows):
    ok = [r for r in rows if r["strictPipelineSuccess"] is True]
    inp = sum(r["inputTokensKnown"] for r in rows)
    out = sum(r["outputTokensKnown"] for r in rows)
    return dict(
        cases=len(rows),
        initialExact=sum(r["initialExact"] for r in rows),
        hardSuccess=sum(r["hardSuccess"] for r in rows),
        strictPipelineSuccess=len(ok),
        physicalInputs=sum(r["physicalInputs"] for r in rows),
        physicalInvalid=sum(r["physicalInvalid"] for r in rows),
        actualContractIllegal=sum(r["actualContractGrade"]["illegal"] for r in rows),
        expectedContractIllegal=sum(r["expectedGrade"]["illegal"] for r in rows),
        optimalObservedSteps=sum(r["optimalObservedSteps"] for r in rows),
        compileCalls=sum(r["compileCalls"] for r in rows),
        stepCalls=sum(r["stepCalls"] for r in rows),
        totalLogicalCalls=sum(r["allCalls"] for r in rows),
        inputTokensKnown=inp,
        outputTokensKnown=out,
        unknownUsage=sum(r["unknownUsage"] for r in rows),
        hypotheticalDollarsAt1In4OutPerMillion=(inp + 4 * out) / 1e6,
        activeMs=sum(r["activeWallMs"] for r in rows),
        compilePlusActiveMs=sum(r["endToEndMs"] for r in rows),
        successfulPipelineMs=percentile([r["endToEndMs"] for r in ok]),
        readyToInputMs=percentile([x for r in rows for x in r["readyToInputMs"]]),
        frameAgeMs=percentile([x for r in rows for x in r["frameAgeMs"]]),
        eventToObservedMs=percentile(
            [x["latencyMs"] for r in rows for x in r["changeLagMs"]]
        ),
        failed=[r["caseId"] for r in rows if not r["strictPipelineSuccess"]],
    )


def main():
    f = verify()
    truth = {
        q["id"]: normalize(q["expected"])[0]
        for q in load(ROOT / "dispatch_lab/holdout.json")
    }
    compiled = {
        r["id"]: r for r in load(ROOT / "proof/dispatch-8b-unscored.json")["rows"]
    }
    b = load(ROOT / "proof/dispatch-browser.json")
    refs = load(ROOT / "proof/dispatch-reference.json")
    rows = [per_case(r, truth[r["caseId"]], compiled[r["caseId"]]) for r in b["rows"]]
    ref = [per_case(r, truth[r["caseId"]]) for r in refs["rows"]]
    assert len(rows) == 12 and len(ref) == 8
    groups = {
        m: aggregate([r for r in rows if r["mode"] == m]) for m in ("sparse", "direct")
    }
    paired = []
    for k in f["comparisonIds"]:
        a, b = [
            next(r for r in rows if r["caseId"] == k and r["mode"] == m)
            for m in ("sparse", "direct")
        ]
        objective = truth[k]["objective"]
        objective_field = "value" if objective == "max_value" else "cost"
        av, bv = (
            a["expectedGrade"][objective_field],
            b["expectedGrade"][objective_field],
        )
        both = a["strictPipelineSuccess"] and b["strictPipelineSuccess"]
        paired.append(
            {
                "id": k,
                "objective": objective,
                "samePrimaryObjective": (av == bv) if both else None,
                "primaryObjectiveScores": {"sparse": av, "direct": bv}
                if both
                else None,
                "bothEveryStepObservedOptimal": (
                    a["optimalObservedSteps"] == a["physicalInputs"]
                    and b["optimalObservedSteps"] == b["physicalInputs"]
                )
                if both
                else None,
                "bothStrictSuccess": a["strictPipelineSuccess"]
                and b["strictPipelineSuccess"],
                **{
                    m: {
                        "strictSuccess": r["strictPipelineSuccess"],
                        "value": r["expectedGrade"]["value"],
                        "cost": r["expectedGrade"]["cost"],
                        "wallMs": r["endToEndMs"],
                        "logicalCalls": r["allCalls"],
                        "inputTokensKnown": r["inputTokensKnown"],
                        "outputTokensKnown": r["outputTokensKnown"],
                    }
                    for m, r in (("sparse", a), ("direct", b))
                },
            }
        )
    matched = [p for p in paired if p["bothStrictSuccess"]]
    data = {
        "browserSelection": f["comparisonIds"],
        "pipeline": groups,
        "rows": rows,
        "pairs": paired,
        "matchedStrictSuccesses": len(matched),
        "matchedSamePrimaryObjective": sum(p["samePrimaryObjective"] for p in matched),
        "matchedBothEveryStepObservedOptimal": sum(
            p["bothEveryStepObservedOptimal"] for p in matched
        ),
        "matchedTotals": {
            m: {
                k: sum(r[m][k] for r in matched)
                for k in (
                    "wallMs",
                    "logicalCalls",
                    "inputTokensKnown",
                    "outputTokensKnown",
                    "value",
                    "cost",
                )
            }
            for m in ("sparse", "direct")
        },
        "reference": {
            "note": "Manually known reference contracts; execution-only, not model success",
            "success": sum(r["hardSuccess"] for r in ref),
            "trials": len(ref),
            "physicalInputs": sum(r["physicalInputs"] for r in ref),
            "physicalInvalid": sum(r["physicalInvalid"] for r in ref),
            "expectedIllegal": sum(r["expectedGrade"]["illegal"] for r in ref),
            "rows": ref,
        },
    }
    (ROOT / "proof/dispatch-browser-scored.json").write_text(
        json.dumps(data, indent=2), encoding="utf8"
    )
    print(
        json.dumps(
            {
                **data,
                "rows": [],
                "reference": {
                    k: v for k, v in data["reference"].items() if k != "rows"
                },
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
