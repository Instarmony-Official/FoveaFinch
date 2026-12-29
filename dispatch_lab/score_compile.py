"""Offline join after all raw model rows have been preserved."""

import json
from pathlib import Path
from .freeze import verify
from .schema import normalize
from compiler_lab.metrics import percentile

ROOT = Path(__file__).resolve().parents[1]


def summarize(rows):
    truth = [r for r in rows if r["expected"]["decision"] == "execute"]
    non = [r for r in rows if r["expected"]["decision"] != "execute"]
    predicted = [
        r for r in rows if r["actual"] and r["actual"]["decision"] == "execute"
    ]
    attempts = [r for r in rows if r["finish"] != "unrun_budget_or_runtime"]
    exact = sum(r["actual"] == r["expected"] for r in truth)
    return dict(
        n=len(rows),
        allExact=sum(r["actual"] == r["expected"] for r in rows),
        executeTruth=len(truth),
        executeExact=exact,
        executeCoverage=sum(
            r["actual"] is not None and r["actual"]["decision"] == "execute"
            for r in truth
        ),
        executePredicted=len(predicted),
        executePrecision=exact / len(predicted) if predicted else None,
        falseExecuteNonExecutable=sum(r in predicted for r in non),
        clarifyExact=[
            sum(
                r["actual"] == r["expected"]
                for r in non
                if r["expected"]["decision"] == "clarify"
            ),
            sum(r["expected"]["decision"] == "clarify" for r in non),
        ],
        rejectExact=[
            sum(
                r["actual"] == r["expected"]
                for r in non
                if r["expected"]["decision"] == "reject"
            ),
            sum(r["expected"]["decision"] == "reject" for r in non),
        ],
        invalid=sum(r["actual"] is None for r in rows),
        calls=len(attempts),
        inputTokensKnown=sum(r["inputTokens"] or 0 for r in attempts),
        outputTokensKnown=sum(r["outputTokens"] or 0 for r in attempts),
        unknownUsage=sum(
            r["inputTokens"] is None or r["outputTokens"] is None for r in attempts
        ),
        wallRequestMs=sum(r["elapsedMs"] for r in attempts),
        latencyMs=percentile([r["elapsedMs"] for r in attempts]),
        finishReasons={
            k: sum(r["finish"] == k for r in rows)
            for k in sorted({r["finish"] for r in rows})
        },
    )


def main():
    f = verify()
    labels = {
        r["id"]: normalize(r["expected"])[0]
        for r in json.loads(
            (ROOT / "dispatch_lab/holdout.json").read_text(encoding="utf8")
        )
    }
    assert len(labels) == 12 and all(labels.values())
    out = {}
    for model in ("8b", "4b"):
        source = ROOT / "proof" / ("dispatch-" + model + "-unscored.json")
        if not source.exists():
            continue
        d = json.loads(source.read_text(encoding="utf8"))
        assert len(d["rows"]) == 12 and set(labels) == {r["id"] for r in d["rows"]}
        rr = [{**r, "expected": labels[r["id"]]} for r in d["rows"]]
        out[model] = {
            "metadata": {k: v for k, v in d.items() if k != "rows"},
            "rows": rr,
            "summary": summarize(rr),
            "browserSelectedSummary": summarize(
                [r for r in rr if r["id"] in f["comparisonIds"]]
            ),
        }
    (ROOT / "proof/dispatch-compiler-scored.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False), encoding="utf8"
    )
    print(
        json.dumps(
            {
                m: {"all": r["summary"], "selected": r["browserSelectedSummary"]}
                for m, r in out.items()
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
