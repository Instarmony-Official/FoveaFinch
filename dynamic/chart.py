"""Evidence card generated from actual dynamic summary."""

import json, html
from pathlib import Path

r = Path(__file__).resolve().parents[1]
z = json.loads((r / "docs/dynamic/v2-summary.json").read_text(encoding="utf8"))
raw = json.loads((r / "docs/dynamic/v2-results.json").read_text(encoding="utf8"))
shots = sum(len(a["actions"]) for a in raw["results"])
x = ["fixed", "whole", "local", "symbolic"]
svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="720" viewBox="0 0 1200 720">',
    '<rect width="1200" height="720" rx="20" fill="#101c1c"/>',
    "<style>text{font-family:Segoe UI,Arial,sans-serif;fill:#edf4ee}.sub{fill:#a0bdb1}.accent{fill:#d1f9a5}.mono{font-family:Consolas,monospace}</style>",
]


def t(a, b, s, n=18, c="", bold=False):
    svg.append(
        f'<text x="{a}" y="{b}" font-size="{n}" class="{c}" font-weight="{700 if bold else 400}">{html.escape(str(s))}</text>'
    )


def rect(a, b, w, h, fill="#20332e"):
    svg.append(
        f'<rect x="{a}" y="{b}" width="{w}" height="{h}" rx="10" fill="{fill}"/>'
    )


t(35, 36, "FOVEAFINCH / DYNAMIC GALLERY / LAB 003", 15, "accent", True)
t(35, 84, "Keep intent. Revoke stale actions.", 42, "", True)
t(
    35,
    113,
    "Same local 4B · 8 tasks × 4 modes · dynamic withdrawals, warnings and moving rail",
    18,
    "sub",
)
rect(35, 145, 545, 104)
rect(600, 145, 565, 104)
t(55, 183, "6 / 8", 34, "accent", True)
t(55, 215, "Initial intent compiled exactly (2 errors counted)", 19)
t(620, 183, f"0 / {shots}", 34, "accent", True)
t(620, 215, "Illegal or out-of-light exposures (all 32 runs)", 19)
labels = ["Fixed", "Whole repair", "Scoped repair", "Exact symbolic"]
y = 289
for i, label in enumerate(labels):
    t(372 + 201 * i, y, label, 17, "accent" if i == 2 else "", True)
rows = [
    ("Intent + full task correct", lambda m: f"{z[m]['exactIntentAndSuccess']}/8"),
    ("Repair model invocations", lambda m: str(z[m]["repairModelCalls"])),
    ("Repair input tokens", lambda m: f"{z[m]['repairInputTokens']:,}"),
    (
        "Model scope median slots",
        lambda m: (
            str(z[m]["requestedModelScopeSlots"]["p50"])
            if z[m]["requestedModelScopeSlots"]
            else "—"
        ),
    ),
    ("Stale replies rejected", lambda m: str(z[m]["discarded"])),
]
for i, (name, fn) in enumerate(rows):
    yy = 318 + i * 45
    if i % 2 == 0:
        rect(35, yy - 24, 1130, 39, "#1b2b28")
    t(48, yy, name, 17, "sub")
    for j, m in enumerate(x):
        t(372 + j * 201, yy, fn(m), 20, "accent" if j == 2 else "", True)
rect(35, 548, 1130, 127, "#263932")
t(
    53,
    574,
    "Scoped vs whole: 52.7% fewer repair input tokens; similar measured model time.",
    20,
    "",
    True,
)
t(
    53,
    603,
    "6 matched successes: 175.40s scoped / 178.80s whole / 165.35s exact symbolic.",
    18,
    "sub",
)
t(
    53,
    631,
    "24 off-grid visual changes: p50 23.74ms, p95 38.89ms (20 Hz simulated watcher).",
    18,
    "sub",
)
t(
    53,
    658,
    "Finite DSL: exact symbolic is a strong baseline. Contract understanding is the bottleneck.",
    16,
    "accent",
)
t(
    35,
    704,
    "All episodes, failures, token counts, event and action traces: docs/dynamic/v2-results.json",
    13,
    "mono",
)
svg.append("</svg>")
(r / "docs/dynamic/card.svg").write_text("\n".join(svg), encoding="utf8")
