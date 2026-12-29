"""Compose a labeled evidence graphic from archived actual editor raster outputs."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import os

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs/editor"
OUT = DOC / "card.png"
canvas = Image.new("RGB", (1600, 1080), "#081525")
d = ImageDraw.Draw(canvas)
FONT = Path(os.getenv("WINDIR", "C:/Windows")) / "Fonts"


def font(n, b=False):
    try:
        return ImageFont.truetype(
            str(FONT / ("segoeuib.ttf" if b else "segoeui.ttf")), n
        )
    except OSError:
        return ImageFont.truetype("DejaVuSans-Bold.ttf" if b else "DejaVuSans.ttf", n)


def text(x, y, s, n=24, c="#ecf3ff", b=False):
    d.text((x, y), s, font=font(n, b), fill=c)


def box(x, y, w, h, fill="#10243b", outline=None):
    d.rounded_rectangle(
        (x, y, x + w, y + h), radius=16, fill=fill, outline=outline, width=2
    )


def img(path, x, y, w, h, sampling=Image.Resampling.NEAREST):
    a = Image.open(path).convert("RGB")
    a.thumbnail((w, h), sampling) if a.width > w or a.height > h else None
    scale = min(w / a.width, h / a.height)
    a = a.resize(
        (max(1, int(round(a.width * scale))), max(1, int(round(a.height * scale)))),
        sampling,
    )
    canvas.paste(a, (x + (w - a.width) // 2, y + (h - a.height) // 2))


text(65, 40, "FOVEAFINCH  /  LAB 010", 23, "#76b8ff", True)
text(65, 78, "The missing ingredient is a plan.", 56, b=True)
text(
    68,
    152,
    "Same actual JS Paint editor. Same visible pixels and guarded UI executor.",
    25,
    "#abc1da",
)
box(64, 204, 710, 170)
box(826, 204, 710, 170)
text(90, 223, "ONE-STEP REACTIVE OPTIMIZER", 21, "#c5d2e5", True)
text(90, 255, "3 / 8", 66, "#ffb09f", True)
text(340, 274, "Exact actual PNG exports", 22, "#ffb09f")
text(850, 223, "INDEPENDENT VISIBLE-PLAN CEILING", 21, "#c5d2e5", True)
text(850, 255, "8 / 8", 66, "#78e2bd", True)
text(1100, 274, "Exact actual PNG exports", 22, "#78e2bd")
text(
    66,
    398,
    "T07  •  Retain an interior region, change its orientation and palette",
    26,
    b=True,
)
x = [64, 440, 816, 1192]
heads = ["ACTUAL EDITOR", "VISIBLE GOAL", "REACTIVE FINAL", "AUTHORED FINAL"]
foot = [
    "Start screenshot (crop)",
    "Required 24 × 48 RGB",
    "Local optimum; no export",
    "Actual PNG; exact match",
]
for i in range(4):
    box(x[i], 449, 344, 378)
    text(
        x[i] + 18,
        467,
        heads[i],
        21,
        ["#a7d0ff", "#a7d0ff", "#ffb09f", "#78e2bd"][i],
        True,
    )
    text(x[i] + 18, 785, foot[i], 17, "#d4e3f3")
p = DOC / "author-visible/T07/initial-screen.png"
a = (
    Image.open(p)
    .convert("RGB")
    .crop((0, 0, 210, 135))
    .resize((315, 202), Image.Resampling.NEAREST)
)
canvas.paste(a, (79, 544))
img(ROOT / "editor_lab/tasks/T07/reference.png", x[1] + 84, 520, 176, 242)
img(
    DOC / "diagnostic-evidence/T07-reactive/final-visible-canvas.png",
    x[2] + 84,
    520,
    176,
    242,
)
img(DOC / "diagnostic-evidence/T07-author/actual-output.png", x[3] + 84, 520, 176, 242)
text(67, 854, "37/37", 48, "#78e2bd", True)
text(250, 866, "admitted real editing macros passed exact RGB postconditions", 25)
text(
    67,
    922,
    "All 16 frozen trial rows retained. No incorrect PNG was exported.",
    23,
    "#abc1da",
)
text(
    67,
    969,
    "Correct plans were independently authored by exact visible-pixel search, not measured LLM inference.",
    21,
    "#d4e3f3",
)
text(
    67,
    1001,
    "Timing excludes offline author planning. Narrow editor skill; no claim of general CUA or Skydive victory.",
    20,
    "#a6bbd0",
)
canvas.save(OUT, optimize=True)
print(OUT.relative_to(ROOT))
