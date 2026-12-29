"""Generate evidence card from measured browser and model summaries."""

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "docs/fielddesk"
data = json.loads((D / "summary.json").read_text(encoding="utf8"))
a, b = (data["modes"][m] for m in ("adaptive", "whole"))
bigger = json.loads((D / "larger-subset-scored.json").read_text(encoding="utf8"))[
    "summary"
]
svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="780" viewBox="0 0 1200 780">',
    '<rect width="1200" height="780" rx="18" fill="#101b1d"/>',
    "<style>text{font-family:Segoe UI,Arial,sans-serif;fill:#e2e9df}.muted{fill:#9db6ad}.gold{fill:#e4c674}.warn{fill:#f2a092}.mono{font-family:Consolas,monospace}</style>",
]


def t(x, y, v, n=18, c="", bold=False):
    svg.append(
        f'<text x="{x}" y="{y}" font-size="{n}" class="{c}" font-weight="{700 if bold else 400}">{html.escape(str(v))}</text>'
    )


def box(x, y, w, h, fill="#1a2d2e"):
    svg.append(
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}"/>'
    )


t(37, 39, "FOVEAFINCH / FIELD DESK / LAB 005", 16, "gold", True)
t(37, 88, "Review once. React continuously.", 42, "", True)
t(
    37,
    118,
    "24 actual browser missions · same confirmed typed contracts · no model calls during execution",
    17,
    "muted",
)
for x, number, caption in [
    (37, f"{a['success']}/12 · {b['success']}/12", "Exact missions, adaptive / fixed"),
    (
        415,
        f"{a['illegal'] + b['illegal']} / {a['shots'] + b['shots']}",
        "Illegal / all actual exposures",
    ),
    (
        793,
        f"{100 * (1 - a['reads'] / b['reads']):.1f}%",
        "Fewer whole-frame pixel reads",
    ),
]:
    box(x, 143, 370, 100)
    t(x + 17, 190, number, 36, "gold", True)
    t(x + 17, 219, caption, 16, "muted")
t(42, 285, "LIVE EXECUTION", 16, "gold", True)
t(690, 285, "Adaptive / scoped", 18, "gold", True)
t(954, 285, "Fixed 60Hz / whole", 18, "", True)
spec = [
    (
        "Frame reads / active second",
        f"{a['readsPerActiveSecond']:.1f}",
        f"{b['readsPerActiveSecond']:.1f}",
    ),
    (
        "Total active wall time",
        f"{a['totalActiveElapsedMs'] / 1000:.2f}s",
        f"{b['totalActiveElapsedMs'] / 1000:.2f}s",
    ),
    (
        "Rendered opportunity → input p50 / p95",
        f"{a['renderedOpportunityToInputMs']['p50']:.1f} / {a['renderedOpportunityToInputMs']['p95']:.1f} ms",
        f"{b['renderedOpportunityToInputMs']['p50']:.1f} / {b['renderedOpportunityToInputMs']['p95']:.1f} ms",
    ),
    (
        "Observed change lag p50 / p95",
        f"{a['eventToObservedMs']['p50']:.1f} / {a['eventToObservedMs']['p95']:.1f} ms",
        f"{b['eventToObservedMs']['p50']:.1f} / {b['eventToObservedMs']['p95']:.1f} ms",
    ),
    (
        "Injected UI / transport safety probes",
        f"{data['faults']['passed']}/{data['faults']['total']} passed",
        "Separate tests",
    ),
]
for i, (label, l, r) in enumerate(spec):
    y = 320 + i * 37
    if i % 2 == 0:
        box(37, y - 24, 1127, 35, "#1a2d2e")
    t(50, y, label, 17, "muted")
    t(690, y, l, 19, "warn" if i in (2, 3) else "", True)
    t(954, y, r, 19, "", True)
box(37, 505, 1127, 168, "#27302e")
t(55, 537, "HIGH-LEVEL PROPOSAL IS STILL THE BOTTLENECK", 17, "warn", True)
t(
    55,
    571,
    f"Prespecified 10-subset exact: 4B direct {bigger['single']['allExact']}/10 · 4B decompose {bigger['decompose']['allExact']}/10 · 8B thinking {bigger['larger-direct']['allExact']}/10",
    25,
    "",
    True,
)
t(
    55,
    601,
    "8B used 1,024-token budget; six completions hit length limit. No autonomous authorization.",
    17,
    "muted",
)
t(
    55,
    628,
    "Different quantization/runtime/thinking budgets; public subset follow-up, not a blind result.",
    17,
    "muted",
)
t(
    55,
    654,
    "Adaptive scans less but observes volatile changes later at the tail. Review is a real human cost.",
    17,
    "warn",
)
t(
    37,
    718,
    "Synthetic pixel environment only. Not a Skydive comparison, energy benchmark, or arbitrary website agent.",
    16,
    "muted",
)
t(
    37,
    750,
    "All inputs, wall clocks, full model output and negative tests: docs/fielddesk/",
    14,
    "mono",
)
svg.append("</svg>")
(D / "card.svg").write_text("\n".join(svg), encoding="utf8")
