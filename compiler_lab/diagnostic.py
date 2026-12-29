"""POST-HOC lexical diagnosis only. Does not alter any held-out score or run inference.
Counts invalid executable outputs that could have been exact under a broader
literal-language normalization; tested on the already scored data and therefore NOT a new benchmark."""

import json, collections
from pathlib import Path
from .schema import decode, normalize

ROOT = Path(__file__).resolve().parents[1]
SH = {
    "圆": "circle",
    "圆形": "circle",
    "三角": "triangle",
    "三角形": "triangle",
    "方": "square",
    "方形": "square",
    "正方形": "square",
    "square": "square",
    "triangle": "triangle",
    "circle": "circle",
    "round": "circle",
}
PT = {
    "实心": "plain",
    "无纹": "plain",
    "纯色": "plain",
    "无花纹": "plain",
    "条纹": "striped",
    "线条": "striped",
    "圆点": "dotted",
    "波点": "dotted",
    "点纹": "dotted",
    "dot": "dotted",
    "dots": "dotted",
    "plain": "plain",
    "striped": "striped",
    "dotted": "dotted",
    "solid": "plain",
    "lined": "striped",
    "lines": "striped",
    "polka-dot": "dotted",
}


def lexical(obj):
    if (
        not isinstance(obj, dict)
        or obj.get("decision") != "execute"
        or not isinstance(obj.get("slots"), list)
    ):
        return None
    slots = []
    for s in obj["slots"]:
        if (
            not isinstance(s, list)
            or len(s) < 2
            or not all(isinstance(t, str) for t in s)
        ):
            return None
        # Only exact dictionary aliases and unambiguous shape-vs-texture positions.
        shape = [a for a in s if a in SH]
        textures = [a for a in s if a in PT]
        if len(shape) != 1 or len(shape) + len(textures) != len(s):
            return None
        slots.append([SH[shape[0]], *[PT[a] for a in textures]])
    return normalize({**obj, "slots": slots})[0]


def run(data):
    out = {}
    for m in data["methods"]:
        rows = [r for r in data["rows"] if r["method"] == m]
        invalid = [r for r in rows if r["actual"] is None]
        eligible = [r for r in invalid if r["expected"]["decision"] == "execute"]
        recovered = []
        lexical_valid = []
        for q in eligible:
            candidate = lexical(decode(q["calls"][-1]["raw"]))
            if candidate is not None and candidate.get("decision") == "execute":
                lexical_valid.append(q["id"])
            if candidate == q["expected"]:
                recovered.append(q["id"])
        out[m] = {
            "existingInvalidExecuteTruth": len(eligible),
            "literalAliasesOrTypedFieldOrderYieldValid": len(lexical_valid),
            "literalAliasesOrTypedFieldOrderYieldExact": len(recovered),
            "recoveredExactIds": recovered,
            "notice": "post-hoc exploratory diagnostic; not scored, no rerun, need new holdout for production change",
        }
    return out


if __name__ == "__main__":
    f = ROOT / "docs/compiler/holdout-scored.json"
    out = run(json.loads(f.read_text(encoding="utf8")))
    (ROOT / "docs/compiler/posthoc-lexical-diagnostic.json").write_text(
        json.dumps(out, indent=2), encoding="utf8"
    )
    print(json.dumps(out, indent=2))
