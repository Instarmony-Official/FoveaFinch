"""Render a static native-result card and a clearly labeled actual-step replay."""

import hashlib, json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1] / "docs/babyai"
DATA = json.loads((ROOT / "scored.json").read_text(encoding="utf8"))
RAW = json.loads((ROOT / "formal-runs.json").read_text(encoding="utf8"))
EX = next(r for r in RAW["rows"] if r["seed"] == 1889108424 and r["mode"] == "fast")
FRAMES = ROOT / "exemplar-frames"


def font(n, b=False):
    for f in (
        "C:/Windows/Fonts/segoeuib.ttf" if b else "C:/Windows/Fonts/segoeui.ttf",
        "DejaVuSans-Bold.ttf" if b else "DejaVuSans.ttf",
    ):
        try:
            return ImageFont.truetype(f, n)
        except OSError:
            pass
    return ImageFont.load_default()


def text(d, x, y, s, n=20, color="#e4ece6", bold=False):
    d.text((x, y), str(s), font=font(n, bold), fill=color)


def rect(d, x, y, w, h, color="#243b35"):
    d.rounded_rectangle((x, y, x + w, y + h), 12, fill=color)


def actual(i):
    fn = f"frame-{i:03}.png"
    frame = Image.open(FRAMES / fn).convert("RGB")
    item = EX["timeline"][i]
    assert frame.size == (224, 224)
    assert hashlib.sha256(frame.tobytes()).hexdigest() == item["rgbSha256"]
    return frame, item


def card():
    im = Image.new("RGB", (1300, 920), "#172322")
    d = ImageDraw.Draw(im)
    text(
        d,
        35,
        20,
        "FOVEAFINCH / LAB 009 / INDEPENDENT NATIVE-STEP TASKS",
        19,
        "#e4c875",
        True,
    )
    text(d, 35, 55, "The fast planner solves the puzzle.", 43, bold=True)
    text(
        d,
        35,
        112,
        "BabyAI MiniBossLevel v3.3.0 • partial rendered RGB + mission • four new matched seeds",
        22,
        "#9eb5aa",
    )
    cols = ["fast", "always", "selective"]
    titles = ["FAST ONLY", "ALWAYS STRONG", "SELECTIVE STRONG"]
    for i, (m, title) in enumerate(zip(cols, titles)):
        x = 35 + 414 * i
        q = DATA["modes"][m]
        rect(d, x, 156, 400, 235)
        text(d, x + 16, 169, title, 21, "#e4c875", True)
        text(
            d,
            x + 16,
            202,
            f"{q['success']}/{q['attempted']} native success",
            28,
            bold=True,
        )
        text(
            d,
            x + 16,
            243,
            f"{q['steps']} steps  |  reward {q['meanRecordedReward']:.4f}",
            20,
        )
        text(
            d,
            x + 16,
            278,
            f"{q['modelCalls']} calls / {q['knownOutputTokens']:,} output tokens",
            20,
        )
        text(
            d,
            x + 16,
            314,
            f"{q['totalResourceWallMs'] / 1000:.2f}s actual resource wall",
            19,
            "#9eb5aa",
        )
        text(
            d,
            x + 16,
            351,
            f"Verified model plans: {q['verifiedModelContractAccepted']}",
            18,
            "#9eb5aa",
        )
    rect(d, 35, 407, 1230, 415)
    text(
        d,
        52,
        421,
        "REAL FAST-ONLY EPISODE / NEW SEED 1889108424 / 62 NATIVE STEPS",
        18,
        "#e4c875",
        True,
    )
    for i, n in enumerate((0, len(EX["timeline"]) - 1)):
        image, _ = actual(n)
        x = 54 + i * 330
        im.paste(image.resize((320, 320), Image.Resampling.NEAREST), (x, 466))
        text(
            d,
            x,
            789,
            "Initial partial view" if i == 0 else "Actual final placement",
            18,
        )
    x = 740
    text(d, x, 466, "AUTHORIZED MISSION", 20, "#9eb5aa", True)
    text(d, x, 502, "Go to the yellow door and put", 24, bold=True)
    text(d, x, 536, "the yellow key next to the green key.", 24, bold=True)
    text(
        d,
        x,
        585,
        f"Native reward +{EX['result']['nativeReward']:.3f}",
        29,
        "#e4c875",
        True,
    )
    text(
        d, x, 634, f"Actual terminal capture {EX['nativeTerminalAtMs'] / 1000:.3f}s", 23
    )
    text(d, x, 672, "The green and yellow keys are visibly", 20)
    text(d, x, 700, "adjacent. All actions are from the actual", 20)
    text(d, x, 728, "sandbox, not a reconstructed layout.", 20)
    text(
        d,
        36,
        835,
        "Selective saved 1/4 model calls vs always; no improvement over the strong symbolic fast-only baseline.",
        20,
        "#f3a291",
        True,
    )
    text(
        d,
        36,
        870,
        "6/7 strong proposals rejected or held; exact authorized fast fallback preserved quality. No general-agent claim.",
        18,
        "#9eb5aa",
    )
    im.save(ROOT / "card.png")


def replay():
    frames = []
    duration = []
    for i, q in enumerate(EX["timeline"]):
        frame, actual_event = actual(i)
        im = Image.new("RGB", (940, 590), "#172322")
        d = ImageDraw.Draw(im)
        text(
            d,
            20,
            12,
            "FOVEAFINCH / BABYAI • ACTUAL EVENT-FRAME REPLAY",
            18,
            "#e4c875",
            True,
        )
        text(d, 20, 44, "Fast-only relative-pixel planner", 31, bold=True)
        im.paste(frame.resize((448, 448), Image.Resampling.NEAREST), (20, 90))
        text(d, 485, 105, "MISSION", 17, "#9eb5aa", True)
        text(d, 485, 139, "Go to the yellow door", 24, bold=True)
        text(d, 485, 169, "and put the yellow key", 24, bold=True)
        text(d, 485, 199, "next to the green key.", 24, bold=True)
        text(
            d,
            485,
            251,
            f"STEP {i:02d} / {EX['result']['stepCount']}",
            25,
            "#e4c875",
            True,
        )
        text(d, 485, 288, f"Actual action: {q['action']}", 23)
        text(d, 485, 325, f"Recorded frame clock: {q['atMs'] / 1000:.3f}s", 20)
        d.rectangle((485, 366, 900, 376), fill="#243b35")
        d.rectangle(
            (485, 366, 485 + int(415 * i / (len(EX["timeline"]) - 1)), 376),
            fill="#e4c875",
        )
        if i == len(EX["timeline"]) - 1:
            text(d, 485, 397, "NATIVE SUCCESS", 23, "#e4c875", True)
            text(
                d,
                485,
                430,
                f"Reward +{EX['result']['nativeReward']:.3f}",
                24,
                bold=True,
            )
        else:
            text(d, 485, 397, "Only observed pixels and mission", 18, "#9eb5aa")
            text(d, 485, 425, "No hidden map • no model call", 18, "#9eb5aa")
        text(d, 485, 488, "Stepped replay: 6 actions/second", 17, "#f3a291")
        text(d, 485, 512, "Not a continuous real-time recording.", 17, "#f3a291")
        text(
            d,
            20,
            552,
            "Official puzzle clock/reward unchanged. This recording contains real rendered event snapshots, no synthetic movement.",
            16,
            "#9eb5aa",
        )
        frames.append(im.convert("P", palette=Image.Palette.ADAPTIVE, colors=128))
        duration.append(
            1300 if i == 0 else 2100 if i == len(EX["timeline"]) - 1 else 170
        )
    frames[0].save(
        ROOT / "exemplar-replay.gif",
        save_all=True,
        append_images=frames[1:],
        duration=duration,
        loop=0,
        optimize=True,
        disposal=2,
    )
    # Decode and verify every frame exists; replay is silent by construction.
    decoded = Image.open(ROOT / "exemplar-replay.gif")
    assert decoded.n_frames == len(frames)
    print(
        "verified GIF",
        decoded.n_frames,
        "frames",
        sum(duration) / 1000,
        "s nominal event replay",
    )


if __name__ == "__main__":
    card()
    replay()
