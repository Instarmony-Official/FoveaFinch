"""Create a static result card from actual preserved official-condition frames."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import json

ROOT = Path(__file__).resolve().parents[1] / "docs/deadline"
data = json.loads((ROOT / "scored.json").read_text(encoding="utf8"))
a, b = [data["modes"][m] for m in ("fast", "async")]
pair = data["pairs"][2]
assert pair["task"] == "click-checkboxes-transfer" and pair["bothSucceeded"]
W, H = 1250, 960
im = Image.new("RGB", (W, H), "#172322")
d = ImageDraw.Draw(im)


def font(size, bold=False):
    for name in (
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
    ):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def t(x, y, text, n=20, c="#e4ece6", bold=False):
    d.text((x, y), text, font=font(n, bold), fill=c)


def box(x, y, w, h, c="#243b35"):
    d.rounded_rectangle((x, y, x + w, y + h), radius=12, fill=c)


t(30, 20, "FOVEAFINCH / LAB 008 / ORIGINAL OFFICIAL 10s", 19, "#e4c875", True)
t(30, 52, "The fast layer can meet a real deadline.", 37, bold=True)
t(
    30,
    105,
    "The full-thinking review did not arrive in time to help. New four-family paired test.",
    21,
    "#9eb5aa",
)
box(30, 150, 1190, 173)
t(48, 161, "SAME FAST CANDIDATE, CACHE, VERIFIER, INITIAL PIXELS", 16, "#e4c875", True)
t(53, 191, "Fast direct", 25, bold=True)
t(635, 191, "Fast + async 8B review", 25, bold=True)
t(
    53,
    225,
    f"{a['success']}/{a['attempted']} successful  |  0 model calls",
    28,
    "#e4c875",
    True,
)
t(
    635,
    225,
    f"{b['success']}/{b['attempted']} successful  |  {b['modelCalls']} model calls",
    28,
    "#e4c875",
    True,
)
t(53, 265, f"{a['knownOutputTokens']:,} output tokens", 22)
t(
    635,
    265,
    f"{b['knownOutputTokens']:,} output tokens  |  {b['lateStaleReplies']}/{b['modelCalls']} stale",
    22,
    "#f3a291",
    True,
)
t(
    53,
    296,
    "All eight planned runs attempted; both modes missed two tasks.",
    16,
    "#9eb5aa",
)

for i, m in enumerate(("fast", "async")):
    x = 30 + i * 602
    box(x, 342, 588, 484)
    t(
        x + 17,
        353,
        ("DIRECT" if m == "fast" else "ASYNC REVIEW") + " / CHECKBOX TRANSFER",
        18,
        "#e4c875",
        True,
    )
    folder = ROOT / "frames" / f"click-checkboxes-transfer-{pair['seed']}-{m}"
    timeline = json.loads((folder / "timeline.json").read_text(encoding="utf8"))
    item = timeline[4]
    img = Image.open(folder / item["file"]).convert("RGB")
    im.paste(img.resize((320, 420), Image.Resampling.NEAREST), (x + 17, 389))
    t(x + 350, 420, "Actual event", 20, "#9eb5aa")
    t(x + 350, 450, f"{item['atMs'] / 1000:.3f}s", 29, bold=True)
    t(x + 350, 489, "4 checks verified", 18)
    t(x + 350, 524, "Submission", 20, "#9eb5aa")
    p = pair[m]
    t(x + 350, 555, f"{p['taskActiveMs']['p50'] / 1000:.3f}s", 29, bold=True)
    t(x + 350, 595, "Raw correctness +1", 18, "#e4c875", True)
    if m == "async":
        t(x + 350, 638, "Model request wall", 18, "#9eb5aa")
        t(x + 350, 662, f"{p['modelWallMs'] / 1000:.2f}s", 25, "#f3a291", True)
        t(x + 350, 695, "Reply discarded", 18, "#f3a291")
    else:
        t(x + 350, 638, "No model request", 18, "#9eb5aa")

t(
    32,
    840,
    "Same-seed screen snapshots, not continuous recording. Official original clock unchanged.",
    18,
    "#9eb5aa",
)
t(
    32,
    872,
    "No strong reply applied; timing variation is not a model gain. One nonterminal result counted as failure.",
    18,
    "#f3a291",
    True,
)
t(
    32,
    906,
    "59 mock-sink + 32 live browser transport fault injections: zero forbidden ordinary inputs.",
    18,
    "#9eb5aa",
)
im.save(ROOT / "card.png")
