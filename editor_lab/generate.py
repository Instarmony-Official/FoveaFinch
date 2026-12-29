"""Preregistered original raster assets and visible target references."""

import hashlib, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
OUT = HERE / "tasks"
TYPES = (
    "full-orientation",
    "simple-trim",
    "full-palette-orientation",
    "full-diagonal-reflection",
    "corner-retain",
    "corner-orientation-palette",
    "interior-orientation-palette",
    "interior-reflection",
)
PALETTE = [
    (221, 60, 80),
    (60, 210, 90),
    (80, 100, 220),
    (240, 200, 50),
    (120, 30, 170),
    (20, 180, 170),
    (20, 80, 160),
    (235, 110, 45),
    (90, 210, 225),
    (235, 110, 190),
    (150, 210, 35),
    (45, 105, 65),
    (190, 160, 90),
    (70, 35, 130),
    (200, 50, 20),
    (20, 120, 190),
    (250, 175, 35),
    (150, 30, 90),
    (40, 145, 55),
    (200, 130, 230),
]
W, H = 120, 96


def asset(rng):
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    pal = np.array(PALETTE)[rng.permutation(len(PALETTE))]
    for i, (y, x) in enumerate(
        ((y, x) for y in range(0, H, 24) for x in range(0, W, 24))
    ):
        fill = tuple(int(q) for q in pal[i])
        d.rectangle([x, y, x + 23, y + 23], fill=fill)
        # Invented asymmetrical visible geometric markers, not copyrighted assets.
        fg = (5, 12, 24) if i % 2 == 0 else (250, 250, 245)
        dx = int(rng.integers(4, 10))
        dy = int(rng.integers(4, 9))
        d.rectangle([x + dx, y + dy, x + dx + 3, y + dy + 12], fill=fg)
        d.rectangle([x + dx, y + dy, x + dx + 10, y + dy + 3], fill=fg)
        d.rectangle(
            [x + 17, y + 17, x + 19, y + 19],
            fill=(255, 255, 255) if i % 3 == 0 else (0, 0, 0),
        )
    return np.array(im)


def generate():
    OUT.mkdir(exist_ok=False, parents=True)
    rows = []
    for i, kind in enumerate(TYPES):
        seed = int.from_bytes(
            hashlib.sha256(f"FoveaFinch-Lab010-visible-asset-v1:{i}".encode()).digest()[
                :4
            ],
            "big",
        )
        r = np.random.default_rng(seed)
        src = asset(r)
        goal = src.copy()
        if i == 0:
            goal = np.rot90(goal, -int(r.choice([1, 2, 3])))
        elif i == 1:
            goal = goal[:48, :72]
        elif i == 2:
            goal = 255 - np.rot90(goal, -int(r.choice([1, 3])))
        elif i == 3:
            goal = np.flip(np.rot90(goal, -int(r.choice([1, 3]))), axis=1)
        elif i == 4:
            x, y = [(72, 48), (72, 0), (0, 48)][int(r.integers(0, 3))]
            goal = goal[y : y + 48, x : x + 48]
        elif i == 5:
            x, y = [(72, 48), (72, 0), (0, 48), (0, 0)][int(r.integers(0, 4))]
            goal = goal[y : y + 48, x : x + 48]
            goal = 255 - np.rot90(goal, -int(r.choice([1, 2, 3])))
        elif i == 6:
            x, y = int(r.choice([24, 48])), int(r.choice([24, 48]))
            goal = goal[y : y + 24, x : x + 48]
            goal = 255 - np.rot90(goal, -int(r.choice([1, 3])))
        else:
            x, y = int(r.choice([24, 48])), 24
            goal = np.flip(goal[y : y + 48, x : x + 48], axis=int(r.integers(0, 2)))
        # Neither input nor target has isolated background-gray pixels, so
        # exact visible boundary extraction at classic theme 100% is possible.
        for a in [src, goal]:
            assert not np.any(np.all(a == 128, axis=2)) and not np.any(
                np.all(a == 127, axis=2)
            )
        task = f"T{i + 1:02d}"
        folder = OUT / task
        folder.mkdir()
        for name, a in (("input", src), ("reference", goal)):
            Image.fromarray(a).save(folder / (name + ".png"))
        rows.append(
            {
                "id": task,
                "seed": seed,
                "genre": kind,
                "inputShape": list(src.shape[:2]),
                "referenceShape": list(goal.shape[:2]),
                "inputSha": hashlib.sha256(
                    (folder / "input.png").read_bytes()
                ).hexdigest(),
                "referenceSha": hashlib.sha256(
                    (folder / "reference.png").read_bytes()
                ).hexdigest(),
                "mission": "Prepare the asset in the real editor to match the provided visible reference exactly; export a PNG.",
            }
        )
    reg = {
        "upstreamTag": "v1.1.0",
        "upstreamCommit": "bd7ae78e33405b1b0632a9c6e6aeb5afc96575fa",
        "license": "MIT",
        "rows": rows,
        "maxEditingMacros": 7,
        "maxUiActions": 120,
        "perEpisodeExecutionSeconds": 45,
        "compare": ["reactive", "author"],
        "score": "same RGB array and dimensions in actual downloaded PNG",
    }
    (HERE / "registration.json").write_text(json.dumps(reg, indent=2), encoding="utf8")
    print([(x["id"], x["seed"], x["inputShape"], x["referenceShape"]) for x in rows])


if __name__ == "__main__":
    generate()
