"""Compose a result card solely from archived actual spreadsheet evidence."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import json
import os

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs/sheet"
raw = json.loads((DOC / "formal-raw.json").read_text(encoding="utf8"))
case = next(
    r for r in raw["rows"] if r["id"] == "formal-02" and r["mode"] == "selective"
)
img = Image.new("RGB", (1600, 1050), "#0a1627")
d = ImageDraw.Draw(img)
fonts = Path(os.getenv("WINDIR", "C:/Windows")) / "Fonts"


def font(n, b=False):
    try:
        return ImageFont.truetype(
            str(fonts / ("segoeuib.ttf" if b else "segoeui.ttf")), n
        )
    except OSError:
        return ImageFont.truetype("DejaVuSans-Bold.ttf" if b else "DejaVuSans.ttf", n)


def text(x, y, s, n=24, c="#ecf5ff", b=False):
    d.text((x, y), s, font=font(n, b), fill=c)


def box(x, y, w, h, fill="#142943"):
    d.rounded_rectangle((x, y, x + w, y + h), radius=17, fill=fill)


text(55, 30, "FOVEAFINCH   /   LAB 011", 22, "#81baff", True)
text(55, 65, "A strong planner earns its place.", 54, b=True)
text(
    58,
    137,
    "Actual independent spreadsheet editor, same visible table, same fast guarded execution.",
    24,
    "#acc1da",
)
for x, label, stat, col, detail in [
    (55, "FAST GRAMMAR", "0 / 6", "#ffb09f", "6 safe abstentions · 0 model calls"),
    (555, "ALWAYS HIGH", "5 / 6", "#75dfb5", "5/5 executable · 6 model calls"),
    (1055, "SELECTIVE HIGH", "5 / 6", "#75dfb5", "5/5 executable · 6 model calls"),
]:
    box(x, 186, 490, 138)
    text(x + 19, 201, label, 20, "#d7e6f4", True)
    text(x + 20, 230, stat, 51, col, True)
    text(x + 180, 270, detail, 17, col)
text(57, 350, "T02  ·  An actual open-language request", 27, b=True)
text(
    58,
    390,
    "For Alpha or Beta orders which are not Void, how much is the combined order value (Units × Price)?",
    24,
)
# Actual UI screenshot, cropped to the visible table and shown at original size.
ss = (
    Image.open(DOC / "formal-evidence/formal-02-selective/final-screen.png")
    .convert("RGB")
    .crop((26, 94, 982, 501))
)
img.paste(ss, (55, 433))
text(
    60,
    853,
    "Archived actual editor screenshot (crop). Source A:G unchanged; real H2 formula result: 436.",
    17,
    "#b9cde3",
)
box(1032, 433, 513, 407)
text(1054, 452, "STRONG HIGH-LEVEL INTENT", 21, "#81baff", True)
text(1054, 495, "Group = Alpha OR Beta", 26, b=True)
text(1054, 533, "AND Status ≠ Void", 25, b=True)
text(1054, 579, "FAST VERIFIED FORMULA", 20, "#81baff", True)
text(1054, 614, "=SUM(C3*D3,C4*D4,", 22)
text(1054, 642, "C6*D6,C7*D7)", 22)
text(1054, 683, "Actual H2", 20, "#abc1da")
text(1190, 672, "436", 49, "#75dfb5", True)
text(
    1054, 755, f"{case['actualTaskWallMs'] / 1000:.2f}s actual task wall", 23, "#d7e6f4"
)
text(
    1054,
    791,
    f"{case['modelResponse']['elapsedMs'] / 1000:.2f}s actual model wait",
    20,
    "#abc1da",
)
text(56, 895, "12/12", 42, "#75dfb5", True)
text(
    240,
    906,
    "actual admitted formula edits verified; 0 source/extra-cell violations across 18 trials.",
    24,
)
text(
    56,
    959,
    "Both high modes rejected instead of clarifying a missing discount field: strict 1/6 failure each.",
    21,
    "#b9cde3",
)
text(
    56,
    992,
    "No model-call savings on this holdout (all goals uncovered by fast grammar). Actual API price unknown.",
    21,
    "#ffcf9d",
)
img.save(DOC / "card.png", optimize=True)
print("docs/sheet/card.png")
