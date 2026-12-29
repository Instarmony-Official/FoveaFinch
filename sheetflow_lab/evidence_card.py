"""Compose a shareable evidence image from actual matched workflow measurements."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import json
import os

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs/sheetflow"
raw = json.loads((DOC / "formal-raw.json").read_text(encoding="utf8"))
scored = json.loads((DOC / "formal-scored.json").read_text(encoding="utf8"))
row = next(
    r for r in raw["rows"] if r["id"] == "formal-dynamic1" and r["mode"] == "global"
)
req = row["requests"][1]
h = next(
    q for q in row["history"] if q.get("sourceEvent") == 1 and q["kind"] == "formula"
)
src = next(j for j in row["events"] if j["kind"] == "source")
a = scored["allSelected"]["direct"]
b = scored["allSelected"]["global"]
canvas = Image.new("RGB", (1600, 1180), "#091629")
d = ImageDraw.Draw(canvas)
fontdir = Path(os.getenv("WINDIR", "C:/Windows")) / "Fonts"


def font(n, b=False):
    try:
        return ImageFont.truetype(
            str(fontdir / ("segoeuib.ttf" if b else "segoeui.ttf")), n
        )
    except OSError:
        return ImageFont.truetype("DejaVuSans-Bold.ttf" if b else "DejaVuSans.ttf", n)


def text(x, y, s, n=24, c="#eef6ff", bold=False):
    d.text((x, y), s, font=font(n, bold), fill=c)


def box(x, y, w, h, fill="#132945"):
    d.rounded_rectangle((x, y, x + w, y + h), radius=17, fill=fill)


text(55, 30, "FOVEAFINCH / LAB 012 / v0.3 RESEARCH PREVIEW", 22, "#86bfff", True)
text(55, 66, "Think globally. Act while thinking.", 53, bold=True)
text(
    56,
    139,
    "Same strong model, same real editor, same strict 9/9 task success.",
    25,
    "#b3c7dd",
)
for x, value, title, desc in [
    (55, "9 / 9", "BOTH MODES", "All selected matched pairs"),
    (550, "−42.1%", "MODEL CALLS", "19 → 11 actual requests"),
    (1045, "−23.9%", "TOTAL TASK WALL", "50.70s → 38.60s"),
]:
    box(x, 185, 488, 135)
    text(x + 20, 201, title, 20, "#b4c9de", True)
    text(x + 20, 230, value, 48, "#79dfbe", True)
    text(x + 20, 282, desc, 19, "#e1ebf7")
text(
    56,
    346,
    "ACTUAL DYNAMIC RUN   ·   one goal revised, another still authorized",
    26,
    bold=True,
)
text(
    56,
    386,
    "New H3 decision is pending. The source changes. The old, valid H2 contract updates locally.",
    23,
)
# actual screenshot including the telemetry bar outside the real editor
ss = (
    Image.open(DOC / "formal-evidence/formal-dynamic1-global/result-04-H2.png")
    .convert("RGB")
    .crop((25, 94, 1150, 646))
)
ss = ss.resize((953, 468), Image.Resampling.LANCZOS)
canvas.paste(ss, (55, 427))
text(
    56,
    908,
    "Actual editor frame after H2 changed 3 → 2; new H3 remains blank here.",
    19,
    "#b7cbe0",
)
box(1028, 427, 515, 468)
text(1049, 447, "ACTUAL WALL CLOCK (s)", 21, "#8cbfff", True)
x0, x1 = 1050, 1519


def xp(t):
    return x0 + (x1 - x0) * (t - 5000) / 3100


for k in [5000, 6000, 7000, 8000]:
    x = xp(k)
    d.line((x, 499, x, 656), fill="#294769", width=1)
    text(x - 13, 662, str(k // 1000), 17, "#a7bdd5")
text(1049, 486, "HIGH PLANNER REQUEST 2", 18, "#d7e6f4", True)
d.rounded_rectangle(
    (xp(req["sentMs"]), 520, xp(req["receivedMs"]), 561), radius=7, fill="#4d8dd4"
)
text(1050, 566, f"{req['sentMs'] / 1000:.3f} → {req['receivedMs'] / 1000:.3f}s", 20)
text(1049, 600, "LOCAL H2 UPDATE", 18, "#d7e6f4", True)
d.rounded_rectangle(
    (xp(h["firstInputMs"]), 625, xp(h["doneAtMs"]), 653), radius=7, fill="#74dfb8"
)
text(
    1050,
    705,
    f"{h['firstInputMs'] / 1000:.3f}s  →  {h['doneAtMs'] / 1000:.3f}s",
    22,
    "#79dfbe",
    True,
)
text(1050, 750, f"{h['firstInputMs'] - src['observedMs']:.1f} ms", 43, "#79dfbe", True)
text(1050, 809, "Observed source → first input", 21)
text(1050, 842, "Actual verified completion before high reply", 18, "#b7cbe0")
text(57, 955, "−42.8%", 43, "#79dfbe", True)
text(
    246,
    970,
    "total reported tokens · 16,605 → 9,505. Complex stratum: 46.0% less task wall.",
    25,
)
text(
    57,
    1022,
    "21/21 real formula edits verified in EACH high mode; 0 out-of-scope actual input rows.",
    24,
)
text(
    57,
    1066,
    "Local overlap exists in both policies; simple tasks save no calls. First input is not faster under global mode.",
    20,
    "#c0d3e5",
)
text(
    57,
    1110,
    "All 27 actual trials retained. Fictional local sheets; actual API dollars unknown; no Skydive win claimed.",
    20,
    "#ffce9f",
)
canvas.save(DOC / "card.png", optimize=True)
print("docs/sheetflow/card.png")
