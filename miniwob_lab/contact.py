"""Build a labelled contact sheet from actual event snapshots, not video."""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1] / "docs/miniwob"
FRAMES = ROOT / "primary-frames"
W, H = 1590, 970
im = Image.new("RGB", (W, H), "#172322")
draw = ImageDraw.Draw(im)


def font(size, bold=False):
    names = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
    ]
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def t(x, y, txt, size=22, color="#e4ece6", bold=False):
    draw.text((x, y), txt, font=font(size, bold), fill=color)


data = json.loads((ROOT / "scored.json").read_text(encoding="utf-8"))
seed = 1153984859
pairs = [p for p in data["pairs"] if p["condition"] == "relaxed" and p["seed"] == seed]
assert len(pairs) == 1
p = pairs[0]

t(41, 21, "FOVEAFINCH / LAB 007 / SCREEN EVIDENCE", 19, "#e4c875", True)
t(41, 54, "One shared task, different execution paths", 45, bold=True)
t(
    41,
    117,
    "Actual MiniWoB++ v1.1 event snapshots, not a continuous recording. Nonstandard 300-second condition.",
    23,
    "#9eb5aa",
)
t(
    41,
    150,
    "Both modes failed all four original 10-second trials. Same seed and identical initial RGB in this relaxed pair.",
    21,
    "#f3a291",
)

panels = [
    (
        "sparse",
        0,
        "COMMON START",
        "0.00s  |  Identical initial RGB",
        "#9eb5aa",
        "No boxes selected",
    ),
    (
        "sparse",
        13,
        "SPARSE SEQUENCE",
        "95.06s  |  Before Submit",
        "#e4c875",
        "Five checked boxes; submitted at 95.42s",
    ),
    (
        "direct",
        9,
        "DIRECT STEP MODEL",
        "266.76s  |  Before final deadline",
        "#f3a291",
        "One checked box; timed out",
    ),
]
for i, (mode, idx, title, subtitle, accent, foot) in enumerate(panels):
    x = 35 + 510 * i
    draw.rounded_rectangle((x, 198, x + 500, 930), 12, fill="#243b35")
    t(x + 12, 206, title, 20, accent, True)
    t(x + 12, 234, subtitle, 19)
    timeline = json.loads((FRAMES / mode / "timeline.json").read_text(encoding="utf-8"))
    item = timeline[idx]
    sample = Image.open(FRAMES / mode / item["file"]).convert("RGB")
    assert sample.size == (160, 210)
    im.paste(sample.resize((480, 630), Image.Resampling.NEAREST), (x + 10, 268))
    t(x + 12, 902, foot, 19, accent, True)
t(
    40,
    938,
    "Official raw correctness: Sparse +1; Direct -1. No matched successful pair, no equal-quality speed/cost claim.",
    20,
    "#f3a291",
)
im.save(ROOT / "contact.png")
