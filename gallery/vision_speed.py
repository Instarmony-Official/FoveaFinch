"""Frozen image microbenchmark: exact observation equality, matched threshold implementations.
Rendering and JPEG preparation occur outside timed intervals."""

from pathlib import Path
import json, time, statistics
from .scene import World
from .vision import read
from .vision_eval import perturb

ROOT = Path(__file__).resolve().parents[1]


def stats(samples):
    s = sorted(samples)
    return {
        "p50": round(statistics.median(s), 3),
        "p95": round(s[round(0.95 * (len(s) - 1))], 3),
        "mean": round(statistics.mean(s), 3),
    }


def main():
    frames = [
        perturb(World(seed, 1).frame(t), mode)
        for seed in range(2001, 2017)
        for t in (0.23, 1.43, 2.68, 4.1)
        for mode in ("raw", "jpeg")
    ]
    timings = {"numpy": [], "opencv": []}
    same = 0
    read(frames[0], "numpy")
    read(frames[0], "opencv")
    for i, f in enumerate(frames):
        for repeat in range(3):
            results = {}
            for mode in (
                ("numpy", "opencv") if (i + repeat) % 2 == 0 else ("opencv", "numpy")
            ):
                start = time.perf_counter()
                results[mode] = read(f, mode)
                timings[mode].append((time.perf_counter() - start) * 1000)
            same += results["numpy"] == results["opencv"]
    data = {
        "frames": len(frames),
        "pairedReads": len(frames) * 3,
        "exactlyEqual": same,
        "timingsMs": {m: stats(v) for m, v in timings.items()},
        "individualMs": timings,
    }
    print({k: v for k, v in data.items() if k != "individualMs"})
    (ROOT / "proof" / "gallery-vision-speed.json").write_text(
        json.dumps(data, indent=2), encoding="utf8"
    )
    if same != len(frames) * 3:
        raise SystemExit("threshold implementation changed observations")


if __name__ == "__main__":
    main()
