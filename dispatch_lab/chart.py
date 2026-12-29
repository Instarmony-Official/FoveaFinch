"""Evidence card from frozen, scored new-domain results."""

import html, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "docs/dispatch"
c = json.loads((D / "compiler-scored.json").read_text(encoding="utf8"))
b = json.loads((D / "browser-scored.json").read_text(encoding="utf8"))
a, d = (b["pipeline"][m] for m in ("sparse", "direct"))
x, y = (c[m]["summary"] for m in ("8b", "4b"))
matched = b["matchedStrictSuccesses"]
m = b["matchedTotals"]
svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="820" viewBox="0 0 1200 820">',
    '<rect width="1200" height="820" rx="18" fill="#142624"/>',
    "<style>text{font-family:Segoe UI,Arial,sans-serif;fill:#e0ece1}.muted{fill:#a2bcb0}.gold{fill:#e5c977}.warn{fill:#ffae91}</style>",
]


def t(x, y, s, n=18, c="", bold=False):
    svg.append(
        f'<text x="{x}" y="{y}" font-size="{n}" class="{c}" font-weight="{700 if bold else 400}">{html.escape(str(s))}</text>'
    )


def box(x, y, w, h, col="#203932"):
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="{col}"/>')


t(37, 36, "FOVEAFINCH / GARDEN DISPATCH / LAB 006", 16, "gold", True)
t(37, 82, "Think deeply. Act sparsely.", 42, "", True)
t(
    37,
    114,
    "New resource-aware task domain · full native thinking · real local browser · failed plans counted",
    17,
    "muted",
)
box(37, 139, 1126, 147)
t(54, 168, "HIGH-LEVEL INTENT — 12 NEW INDEPENDENT INSTRUCTIONS", 15, "gold", True)
t(
    54,
    205,
    f"8B thinking   {x['allExact']}/12 exact     vs     4B direct   {y['allExact']}/12 exact",
    29,
    "",
    True,
)
t(
    54,
    236,
    f"8B output {x['outputTokensKnown']:,} tokens / {x['latencyMs']['p50'] / 1000:.1f}s p50; 4B {y['outputTokensKnown']:,} tokens / {y['latencyMs']['p50'] / 1000:.1f}s p50.",
    18,
    "muted",
)
t(
    54,
    262,
    "8B 4,096-token budget; two length limits. Different engines and reasoning. Not yet reliable automatic authorization.",
    15,
    "warn",
)
t(37, 320, "REAL PIPELINE — SAME SIX PRESELECTED MISSIONS", 17, "gold", True)
t(640, 320, "Sparse / local skill", 19, "gold", True)
t(934, 320, "Direct 8B per step", 19, "", True)
values = [
    (
        "Exact intent + hard mission success",
        f"{a['strictPipelineSuccess']}/6",
        f"{d['strictPipelineSuccess']}/6",
    ),
    (
        "Shared initial compile + step calls",
        f"{a['compileCalls']} + {a['stepCalls']}",
        f"{d['compileCalls']} + {d['stepCalls']}",
    ),
    (
        "Known total input / output tokens",
        f"{a['inputTokensKnown']:,} / {a['outputTokensKnown']:,}",
        f"{d['inputTokensKnown']:,} / {d['outputTokensKnown']:,}",
    ),
    (
        "Compile + active wall time, all cases",
        f"{a['compilePlusActiveMs'] / 1000:.1f}s",
        f"{d['compilePlusActiveMs'] / 1000:.1f}s",
    ),
    (
        "Physical invalid inputs / all real inputs",
        f"{a['physicalInvalid']}/{a['physicalInputs']}",
        f"{d['physicalInvalid']}/{d['physicalInputs']}",
    ),
    (
        "Current-view optimal step selections",
        f"{a['optimalObservedSteps']}/{a['physicalInputs']}",
        f"{d['optimalObservedSteps']}/{d['physicalInputs']}",
    ),
]
for i, (label, left, right) in enumerate(values):
    yy = 356 + i * 37
    if i % 2 == 0:
        box(37, yy - 24, 1126, 35, "#203932")
    t(51, yy, label, 17, "muted")
    t(640, yy, left, 20, "", True)
    t(934, yy, right, 20, "", True)
box(37, 591, 1126, 119, "#2d3b31")
t(
    54,
    621,
    f"Matched strict successes: {matched}/6 · equal primary objective {b['matchedSamePrimaryObjective']}/{matched} · ref. 8/8",
    21,
    "gold",
    True,
)
if matched:
    t(
        54,
        653,
        f"Matched wall totals: {m['sparse']['wallMs'] / 1000:.1f}s sparse skill vs {m['direct']['wallMs'] / 1000:.1f}s direct.",
        19,
        "",
        True,
    )
    t(
        54,
        680,
        f"Matched output tokens: {m['sparse']['outputTokensKnown']:,} vs {m['direct']['outputTokensKnown']:,}. All compile costs included.",
        17,
        "muted",
    )
else:
    t(
        54,
        655,
        "No matched success: do not infer cost superiority at equal quality.",
        19,
        "warn",
    )
t(
    37,
    744,
    "No actual paid inference · no time compression · 2 shared initial compile failures counted · human review not timed.",
    15,
    "muted",
)
t(
    37,
    773,
    "Known finite visual skill, not arbitrary web control. No Skydive head-to-head or proof of frontier intelligence.",
    15,
    "muted",
)
t(
    37,
    802,
    "Raw model output, actual pointer inputs, exact wait clocks and paired video: docs/dispatch/",
    14,
    "muted",
)
svg.append("</svg>")
(D / "card.svg").write_text("\n".join(svg), encoding="utf8")
