"""Score only the completed, preserved 8B raw subset after model run ends."""

import json
from pathlib import Path
from compiler_lab.metrics import percentile, score
from compiler_lab.runner_free import verify

ROOT = Path(__file__).resolve().parents[1]


def main():
    ids = set(verify()["serialIds"])
    raw = json.loads(
        (ROOT / "proof/larger-holdout-unscored.json").read_text(encoding="utf8")
    )
    source = json.loads(
        (ROOT / "docs/compiler/holdout-scored.json").read_text(encoding="utf8")
    )
    assert (
        len(raw["results"]) == len(ids) == 10
        and {q["id"] for q in raw["results"]} == ids
    )
    methods = {}
    for m in source["methods"]:
        rr = [r for r in source["rows"] if r["id"] in ids and r["method"] == m]
        assert len(rr) == 10 and all(r["timingGroup"] == "serial" for r in rr)
        methods[m] = rr
    truth = {r["id"]: r["expected"] for r in methods["single"]}
    rr = []
    for row in raw["results"]:
        rr.append(
            dict(
                **row,
                expected=truth[row["id"]],
                calls=[1],
                timingGroup="serial",
                logicalMs=row["elapsedMs"],
                generationBatchMs=0,
            )
        )
    methods["larger-direct"] = rr
    summary = {m: score(r) for m, r in methods.items()}
    summary["larger-direct"]["finishReasons"] = {
        k: sum(r["finish"] == k for r in rr) for k in sorted({r["finish"] for r in rr})
    }
    summary["larger-direct"]["generationBatchMs"] = None
    out = {
        "note": "Prespecified serial IDs from Lab 004; follow-up after label publication, not blind. Different runtime/quantization/thinking/length budgets.",
        "raw": raw,
        "scoredRows": rr,
        "summary": summary,
        "paired": [
            {
                "id": k,
                "expected": truth[k],
                **{
                    m: next(r["actual"] for r in rows if r["id"] == k)
                    for m, rows in methods.items()
                },
            }
            for k in sorted(ids)
        ],
    }
    (ROOT / "proof/larger-subset-scored.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf8"
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
