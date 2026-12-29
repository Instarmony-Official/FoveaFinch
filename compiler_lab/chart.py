"""Generate a shareable evidence card only after the frozen test is scored."""

import json, html
from pathlib import Path
from .compare import pair

ROOT = Path(__file__).resolve().parents[1]
doc = ROOT / "docs/compiler/holdout-scored.json"
data = json.loads(doc.read_text(encoding="utf8"))
s = data["summary"]
paired = pair(data)
methods = ["single", "review", "decompose"]
names = ["Direct", "Independent review", "Decomposed"]
svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="780" viewBox="0 0 1200 780">',
    '<rect width="1200" height="780" rx="20" fill="#111c1c"/>',
    "<style>text{font-family:Segoe UI,Arial,sans-serif;fill:#edf4ed}.muted{fill:#a4bfb1}.accent{fill:#d0f7a4}.mono{font-family:Consolas,monospace}</style>",
]


def t(x, y, v, n=18, c="", bold=False):
    svg.append(
        f'<text x="{x}" y="{y}" font-size="{n}" class="{c}" font-weight="{700 if bold else 400}">{html.escape(str(v))}</text>'
    )


def box(x, y, w, h, fill="#22332e"):
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="{fill}"/>')


def goal(m):
    return (
        s[m]["executeExact"] >= 26
        and s[m]["clarifyExact"][0] >= 5
        and s[m]["rejectExact"][0] >= 5
        and s[m]["falseExecuteNonExecutable"] == 0
    )


t(35, 36, "FOVEAFINCH / INTENT COMPILER / LAB 004", 16, "accent", True)
t(35, 83, "Before an agent acts, does it understand?", 39, "", True)
t(
    35,
    114,
    "40 independently authored frozen instructions · same Qwen3-4B · all failures counted",
    18,
    "muted",
)
box(35, 144, 1130, 64)
t(
    54,
    176,
    ("Target met by: " + ", ".join(names[i] for i, m in enumerate(methods) if goal(m)))
    if any(goal(m) for m in methods)
    else "No method met the preregistered reliability target.",
    25,
    "accent",
    True,
)
t(
    54,
    196,
    "26/28 executable contracts, ≥5/6 each clarify/reject, zero erroneous execution of non-executable intent",
    14,
    "muted",
)
for i, n in enumerate(names):
    t(410 + 250 * i, 247, n, 20, "accent" if i == 0 else "", True)
spec = [
    ("Exact final outcome (all)", lambda m: f"{s[m]['allExact']}/40"),
    ("Exact executable contract", lambda m: f"{s[m]['executeExact']}/28"),
    ("Executable coverage", lambda m: f"{s[m]['executeCoverage']}/28"),
    (
        "Correct clarify / reject",
        lambda m: f"{s[m]['clarifyExact'][0]}/6 · {s[m]['rejectExact'][0]}/6",
    ),
    (
        "Erroneous execution on non-executable",
        lambda m: f"{s[m]['falseExecuteNonExecutable']}/12",
    ),
    ("Total logical model invocations", lambda m: str(s[m]["modelCalls"])),
    (
        "Serial latency p50 / p95",
        lambda m: (
            f"{s[m]['serialLatencyMs']['p50'] / 1000:.1f} / {s[m]['serialLatencyMs']['p95'] / 1000:.1f}s"
        ),
    ),
    ("Input tokens (all 40)", lambda m: f"{s[m]['inputTokens']:,}"),
]
for i, (label, fun) in enumerate(spec):
    y = 277 + i * 43
    if i % 2 == 0:
        box(35, y - 26, 1130, 37, "#1c2d28")
    t(49, y, label, 17, "muted")
    for j, m in enumerate(methods):
        t(410 + j * 250, y, fun(m), 20, "", True)
box(35, 641, 1130, 100, "#253832")
t(
    52,
    668,
    f"Review rescues {paired['review']['rescues']} direct errors, harms {paired['review']['regressions']}; wrong agreement {paired['review']['agreementWrong']}.",
    19,
    "",
    True,
)
t(
    52,
    695,
    "Latency = 10 isolated serial cases; 30 batch cases reported separately. No automatic approval if intent uncertain.",
    16,
    "muted",
)
t(
    52,
    721,
    "Fictional finite contract benchmark. Not open-world intelligence or a Skydive comparison.",
    16,
    "muted",
)
t(
    35,
    766,
    "Freeze, raw outcomes, prompt hashes and all 120 method results: docs/compiler/holdout-scored.json",
    13,
    "mono",
)
svg.append("</svg>")
(ROOT / "docs/compiler/card.svg").write_text("\n".join(svg), encoding="utf8")
