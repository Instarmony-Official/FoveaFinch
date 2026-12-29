"""Render evidence card from actual external benchmark outcomes."""

import html, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/miniwob"
d = json.loads((OUT / "scored.json").read_text(encoding="utf8"))
task = "click-checkboxes-transfer"
o = d["groups"]["official"][task]
r = d["groups"]["relaxed"][task]
pairs = [
    p
    for p in d["pairs"]
    if p["task"] == task
    and p["condition"] == "relaxed"
    and p["bothSuccessfulSameUtterance"]
]
svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="780" viewBox="0 0 1200 780">',
    '<rect width="1200" height="780" rx="16" fill="#172322"/>',
    "<style>text{font-family:Segoe UI,Arial,sans-serif;fill:#e4ece6}.muted{fill:#9eb5aa}.gold{fill:#e4c875}.warn{fill:#f3a291}</style>",
]


def t(x, y, s, n=18, c="", bold=False):
    svg.append(
        f'<text x="{x}" y="{y}" font-size="{n}" class="{c}" font-weight="{700 if bold else 400}">{html.escape(str(s))}</text>'
    )


def box(x, y, w, h, fill="#243b35"):
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="{fill}"/>')


t(36, 39, "FOVEAFINCH / OUTSIDE OUR OWN WORLDS / LAB 007", 16, "gold", True)
t(36, 85, "Can the skill transfer to a standard UI?", 39, "", True)
t(
    36,
    115,
    "MiniWoB++ v1.1 • original third-party checkboxes-transfer, held-out test-mode seeds • RGB + utterance only",
    16,
    "muted",
)
box(36, 139, 1128, 113)
t(54, 170, "OFFICIAL ORIGINAL 10-SECOND TIMER", 17, "warn", True)
t(
    54,
    210,
    f"Sparse: {o['sparse']['success']}/{o['sparse']['attempted']} attempted    Direct: {o['direct']['success']}/{o['direct']['attempted']} attempted",
    30,
    "",
    True,
)
t(
    54,
    237,
    "Native model waits counted. Official original reward and raw correctness both retained. No timer alteration.",
    15,
    "muted",
)
box(36, 269, 1128, 211)
t(54, 300, "SEPARATE NONSTANDARD 300s CONDITION", 17, "gold", True)
t(660, 300, "Sparse sequence", 19, "gold", True)
t(926, 300, "Direct step model", 19, "", True)
for i, (label, a, b) in enumerate(
    [
        (
            "Full raw reward / attempted",
            f"{r['sparse']['success']}/{r['sparse']['attempted']}",
            f"{r['direct']['success']}/{r['direct']['attempted']}",
        ),
        ("Actual model calls", str(r["sparse"]["calls"]), str(r["direct"]["calls"])),
        (
            "Known completion tokens",
            f"{r['sparse']['knownOutput']:,}",
            f"{r['direct']['knownOutput']:,}",
        ),
        (
            "Wall time incl model waits (all attempts)",
            f"{r['sparse']['activeWallMs'] / 1000:.1f}s",
            f"{r['direct']['activeWallMs'] / 1000:.1f}s",
        ),
    ]
):
    y = 342 + i * 39
    t(54, y, label, 17, "muted")
    t(660, y, a, 20, "", True)
    t(926, y, b, 20, "", True)
box(36, 498, 1128, 124, "#283d33")
t(
    54,
    528,
    f"Quality-matched full successes in relaxed condition: {len(pairs)}",
    20,
    "gold",
    True,
)
if pairs:
    ms = {
        m: sum(q[m]["activeWallMs"] or 0 for q in pairs) / 1000
        for m in ("sparse", "direct")
    }
    tok = {
        m: sum(q[m]["outputTokensKnown"] for q in pairs) for m in ("sparse", "direct")
    }
    t(
        54,
        561,
        f"Matched wall: {ms['sparse']:.1f}s sparse / {ms['direct']:.1f}s direct. Output tokens: {tok['sparse']:,} / {tok['direct']:,}.",
        20,
        "",
        True,
    )
    t(
        54,
        590,
        "This comparison is nonstandard timing, not an official MiniWoB++ benchmark score.",
        16,
        "warn",
    )
else:
    t(
        54,
        561,
        "No matched successful pairs; do not infer equal-quality speed or cost advantage.",
        20,
        "warn",
        True,
    )
    t(
        54,
        590,
        "Report every failure and unrun seed. No answer-specific patches after freeze.",
        16,
        "muted",
    )
t(
    36,
    657,
    "Real adaptation cost: local RapidOCR + pixel contours + action verifier; development 6/7 full raw reward, OCR misses retained.",
    15,
    "muted",
)
t(
    36,
    688,
    "No DOM/fields, no real accounts, no paid inference. Both modes same actual 8B thinking budget and action primitives.",
    15,
    "muted",
)
t(
    36,
    718,
    "The benchmark is externally authored but still a bounded local sandbox. This is not a Skydive head-to-head.",
    15,
    "muted",
)
t(
    36,
    750,
    "All planned/tested rows, original reward, prompts, raw outputs, source hashes and screen evidence: docs/miniwob/",
    14,
    "muted",
)
svg.append("</svg>")
(OUT / "card.svg").write_text("\n".join(svg), encoding="utf8")
