"""Registration and fail-closed hash verification. Never outputs test contents."""

import hashlib, json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
AUTHOR_SHA = "9ce315356834a80959480eb9c17bbc25f60dde0a647789cf190e16168020bfc6"
FILES = (
    "holdout.json",
    "schema.py",
    "prompts.py",
    "PROTOCOL.md",
    "runtime.py",
    "compile_run.py",
)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def create():
    if sha(ROOT / "holdout.json") != AUTHOR_SHA:
        raise RuntimeError("author hash mismatch")
    rows = json.loads((ROOT / "holdout.json").read_text(encoding="utf8"))
    # Only ground-truth stratification; model output is not involved.
    ids = sorted(
        (r["id"] for r in rows if r["expected"]["decision"] == "execute"),
        key=lambda i: hashlib.sha256(
            ("dispatch-six-20261229|" + i).encode()
        ).hexdigest(),
    )[:6]
    assert len(rows) == 12 and len(ids) == 6
    d = {
        "authorSha256": AUTHOR_SHA,
        "files": {n: sha(ROOT / n) for n in FILES},
        "comparisonIds": sorted(ids),
        "cases": 12,
        "method": "Frozen before any model run; no post-result tuning",
        "authorValidation": {
            "en": 6,
            "zh": 6,
            "execute": 8,
            "clarify": 2,
            "reject": 2,
            "staticFeasibleSequences": 368,
            "dynamicFeasibleSequences": 295,
            "staticFirstStepsWithDynamicContinuation": "43/43",
        },
    }
    (ROOT / "freeze.json").write_text(json.dumps(d, indent=2) + "\n", encoding="utf8")
    print("frozen", d["comparisonIds"], d["authorSha256"])


def verify():
    d = json.loads((ROOT / "freeze.json").read_text(encoding="utf8"))
    for name, h in d["files"].items():
        if sha(ROOT / name) != h:
            raise RuntimeError("frozen hash mismatch: " + name)
    return d


if __name__ == "__main__":
    create()
