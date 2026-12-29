"""Join frozen expected labels only AFTER inference. No model import."""

import argparse, json
from pathlib import Path
from .metrics import summarize
from .runner_free import verify

ROOT = Path(__file__).resolve().parents[1]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("file")
    p.add_argument("--write", default=None)
    p.add_argument("--show-errors", action="store_true")
    p.add_argument("--allow-dev-subset", action="store_true")
    a = p.parse_args()
    verify()
    raw = json.loads(Path(a.file).read_text(encoding="utf8"))
    expected = {
        r["id"]: r["expected"]
        for r in json.loads(
            (ROOT / "compiler_lab" / (raw["suite"] + ".json")).read_text(
                encoding="utf8"
            )
        )
    }
    if a.allow_dev_subset:
        if raw["suite"] != "dev":
            raise RuntimeError("subset scoring is development only")
        ids = {r["id"] for r in raw["rows"]}
        expected = {i: e for i, e in expected.items() if i in ids}
    if len(raw["rows"]) != len(expected) * 3:
        raise RuntimeError("incomplete run cannot be scored as complete")
    seen = set()
    for row in raw["rows"]:
        k = (row["id"], row["method"])
        if k in seen or row["method"] not in raw["methods"]:
            raise RuntimeError("duplicate/unknown case method")
        seen.add(k)
        row["expected"] = expected[row["id"]]
    if len(seen) != len(expected) * len(raw["methods"]):
        raise RuntimeError("missing conditions")
    s = summarize(raw)
    result = {**raw, "summary": s}
    if a.write:
        Path(a.write).write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8"
        )
    keys = (
        "n",
        "allExact",
        "executeExact",
        "executeTruth",
        "executeCoverage",
        "executePredicted",
        "falseExecuteNonExecutable",
        "clarifyExact",
        "rejectExact",
        "invalidAbstentions",
        "modelCalls",
        "inputTokens",
        "outputTokens",
        "serialLatencyMs",
        "batchedLatencyMs",
    )
    print(
        json.dumps(
            {m: {k: v[k] for k in keys} for m, v in s.items()},
            ensure_ascii=False,
            indent=2,
        )
    )
    if a.show_errors:
        for row in raw["rows"]:
            if row["actual"] != row["expected"]:
                print(
                    row["id"],
                    row["method"],
                    "actual",
                    row["actual"],
                    "expected",
                    row["expected"],
                    "raw",
                    [c["raw"] for c in row["calls"]],
                )


if __name__ == "__main__":
    main()
