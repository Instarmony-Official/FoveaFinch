"""Independent positional scorer for held-out rendered frames; not imported by agent."""

from collections import Counter
from io import BytesIO
import json, random, time
from pathlib import Path
from PIL import Image, ImageEnhance, ImageFilter
from .scene import World
from .vision import read

ROOT = Path(__file__).resolve().parents[1]


def perturb(frame, mode):
    if mode == "dim":
        return ImageEnhance.Brightness(frame).enhance(0.92)
    if mode == "blur":
        return frame.filter(ImageFilter.GaussianBlur(0.6))
    if mode == "jpeg":
        b = BytesIO()
        frame.save(b, format="JPEG", quality=62)
        b.seek(0)
        return Image.open(b).convert("RGB")
    return frame


def run():
    rows = []
    for mode in ["raw", "dim", "blur", "jpeg"]:
        totals = Counter()
        examples = []
        for seed in range(1001, 1041):
            world = World(seed, 1)
            for t in [0.21, 1.29, 3.01, 7.07]:
                frame = perturb(world.frame(t), mode)
                a, obs = read(frame)
                beam, locations = world.locate(t)
                totals["frames"] += 1
                totals["anchorCorrect"] += int(a is not None and abs(a - beam) < 2.5)
                totals["truth"] += len(locations)
                totals["found"] += len(obs)
                used = set()
                for it in obs:
                    d = [abs(it["x"] - x) + abs(it["y"] - y) for x, y in locations]
                    j = min(range(len(d)), key=d.__getitem__)
                    if d[j] > 19 or j in used:
                        continue
                    used.add(j)
                    actual = world.specs[j]
                    shape = it["shape"] == actual.shape
                    pattern = it["pattern"] == actual.pattern
                    totals["matched"] += 1
                    totals["shapeCorrect"] += shape
                    totals["patternCorrect"] += pattern
                    totals["bothCorrect"] += shape and pattern
                    if not (shape and pattern) and len(examples) < 8:
                        examples.append(
                            dict(
                                seed=seed,
                                t=t,
                                expected=[actual.shape, actual.pattern],
                                detected=[it["shape"], it["pattern"]],
                            )
                        )
        rows.append(dict(mode=mode, **totals, errors=examples))
    print(rows)
    (ROOT / "proof" / "gallery-vision.json").write_text(
        json.dumps(rows, indent=2), encoding="utf8"
    )


if __name__ == "__main__":
    run()
