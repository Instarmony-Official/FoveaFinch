"""Build an evidence card from the exact published summary; no invented metrics."""

import json, html
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
data = json.loads((ROOT / "docs/gallery/summary.json").read_text(encoding="utf8"))[
    "robust"
]
a, b = data["sequence"], data["step"]
m = data["matchedSuccess"]
svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">',
    '<rect width="1200" height="630" rx="22" fill="#111b1b"/>',
    "<style>text{font-family:Inter,Segoe UI,Arial,sans-serif;fill:#e8f0eb} .muted{fill:#9bb3a6}.mono{font-family:Consolas,monospace}.lime{fill:#d2f9a2}</style>",
]


def txt(x, y, s, size=19, cls="", bold=False):
    svg.append(
        f'<text x="{x}" y="{y}" font-size="{size}" class="{cls}" font-weight="{700 if bold else 400}">{html.escape(str(s))}</text>'
    )


def bars(y, label, x1, x2, cap, fmt=lambda v: str(v)):
    txt(44, y, label, 18, "", True)
    for j, (n, col) in enumerate(((x1, "#bce99a"), (x2, "#89a7ae"))):
        yy = y + 13 + j * 30
        svg.append(
            f'<rect x="44" y="{yy}" width="{700 * n / cap:.2f}" height="19" rx="5" fill="{col}"/>'
        )
        txt(760, yy + 16, fmt(n), 18, "mono", True)


txt(44, 41, "FOVEAFINCH   /   GLASS GALLERY   /   LAB 002", 16, "lime", True)
txt(44, 91, "Ask less. Keep the whole task in view.", 40, "", True)
txt(
    44,
    121,
    "Same Qwen3-4B · same 8 tasks and seeds · same pixel controller · honest paired result",
    18,
    "muted",
)
svg += [
    '<rect x="45" y="139" width="14" height="14" rx="3" fill="#bce99a"/>',
    '<rect x="275" y="139" width="14" height="14" rx="3" fill="#89a7ae"/>',
]
txt(67, 152, "Sequence ticket", 17)
txt(297, 152, "One-step ticket", 17)
bars(
    189,
    "Entire task correct  /  higher better",
    a["successes"],
    b["successes"],
    8,
    lambda n: f"{n}/8",
)
bars(285, "Actual model calls  /  lower better", a["modelCalls"], b["modelCalls"], 24)
bars(
    381,
    "Input tokens  /  lower better",
    a["inputTokens"],
    b["inputTokens"],
    b["inputTokens"],
    lambda n: f"{n:,}",
)
txt(895, 204, "1/3", 58, "lime", True)
txt(894, 230, "as many calls", 18, "muted")
txt(
    895,
    306,
    f"{100 * (1 - a['inputTokens'] / b['inputTokens']):.1f}%",
    49,
    "lime",
    True,
)
txt(894, 332, "fewer input tokens", 18, "muted")
txt(895, 408, "Not always faster", 19, "", True)
txt(895, 433, "2/5 matched successes", 15, "muted")
svg.append('<rect x="44" y="478" width="1112" height="108" rx="12" fill="#26332f"/>')
txt(
    62,
    510,
    f"Total measured model time: {a['modelSeconds']:.2f}s vs {b['modelSeconds']:.2f}s (all attempts).",
    20,
    "",
    True,
)
txt(
    62,
    540,
    f"In the five pairs solved by both, scene completion: {m['sequenceSceneSeconds']:.2f}s vs {m['stepSceneSeconds']:.2f}s.",
    17,
    "muted",
)
txt(
    62,
    568,
    "This is a controlled synthetic task, not a proprietary-agent benchmark or an energy measurement.",
    16,
    "muted",
)
txt(
    44,
    611,
    "Raw prompts, model responses, click logs and timing: docs/gallery/robust-comparison.json",
    14,
    "mono",
)
svg.append("</svg>")
(ROOT / "docs/gallery/card.svg").write_text("\n".join(svg), encoding="utf8")
