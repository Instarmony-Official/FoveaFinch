"""Choose final prompt variants only from the predefined DEVELOPMENT retest subset.
Never reads holdout.json. Does not run inference."""

import json, hashlib
from pathlib import Path
from .metrics import score

ROOT = Path(__file__).resolve().parents[1]


def main():
    d = ROOT / "compiler_lab"
    old = json.loads((ROOT / "proof/compiler-dev-v1.json").read_text(encoding="utf8"))
    new = json.loads(
        (ROOT / "proof/compiler-dev-v2-subset.json").read_text(encoding="utf8")
    )
    gold = {
        r["id"]: r["expected"]
        for r in json.loads((d / "dev.json").read_text(encoding="utf8"))
    }
    ids = {r["id"] for r in new["rows"]}
    expected_ids = {
        "D01",
        "D05",
        "D08",
        "D09",
        "D12",
        "D13",
        "D17",
        "D18",
        "D19",
        "D20",
    }
    assert ids == expected_ids and len(new["rows"]) == 30
    for data in (old, new):
        for r in data["rows"]:
            r["expected"] = gold[r["id"]]

    def results(data, m):
        return score([r for r in data["rows"] if r["id"] in ids and r["method"] == m])

    a = {m: results(old, m) for m in old["methods"]}
    b = {m: results(new, m) for m in new["methods"]}

    # Do not sacrifice executable correctness/coverage to win on refusal alone.
    def improved(m):
        x, y = a[m], b[m]
        return (
            y["allExact"] >= x["allExact"]
            and y["executeExact"] >= x["executeExact"]
            and y["falseExecuteNonExecutable"] <= x["falseExecuteNonExecutable"]
        )

    # Direct baseline gets the strongest noninferior prompt. Review uses its matching
    # tested pair, even if review's extra work performs worse. Decomposition independent.
    primary = "v2" if improved("single") else "v1"
    decomp = "v2" if improved("decompose") else "v1"
    source = f'"""Frozen selected prompt paths; selection used development subset only."""\nfrom .prompts_{primary} import DIRECT, INDEPENDENT, ADJUDICATE as REVIEW_ADJUDICATE\nfrom .prompts_{decomp} import ORDER, TEXTURES, ADJUDICATE as DECOMP_ADJUDICATE\n'
    (d / "prompts.py").write_text(source, encoding="utf8")
    z = dict(
        developmentSubset=sorted(ids),
        rule="choose v2 for direct only if all exact and execute exact noninferior and false execute not increased; independently same rule for decomposition; review stays with selected direct variant",
        directAndReview=primary,
        decomposition=decomp,
        v1=a,
        v2=b,
    )
    (ROOT / "proof/compiler-dev-selection.json").write_text(
        json.dumps(z, indent=2), encoding="utf8"
    )
    print("selection", primary, decomp)
    for m in old["methods"]:
        print(
            m,
            [
                (
                    v,
                    z[v][m]["allExact"],
                    z[v][m]["executeExact"],
                    z[v][m]["falseExecuteNonExecutable"],
                    z[v][m]["invalidAbstentions"],
                )
                for v in ("v1", "v2")
            ],
        )


if __name__ == "__main__":
    main()
