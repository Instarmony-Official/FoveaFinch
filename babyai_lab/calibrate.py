"""Collect only visible development screenshots and mission text, not task state."""

from pathlib import Path
import json
from PIL import Image
from .env import LocalEpisode

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "proof/babyai-calibration"


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    rows = []
    for seed in (101, 202, 303, 404):
        with LocalEpisode(seed) as e:
            rows.append(
                {
                    "seed": seed,
                    "mission": e.observe().mission,
                    "shape": list(e.observe().rgb.shape),
                }
            )
            Image.fromarray(e.observe().rgb).save(OUT / f"{seed}-reset.png")
            # Merely rotate in place, permissible calibration in fictional rooms.
            for i in range(3):
                f, done = e.step("right")
                Image.fromarray(f.rgb).save(OUT / f"{seed}-turn-{i + 1}.png")
                if done:
                    break
            rows[-1]["transport"] = e.result()
            print(seed, e.observe().mission, rows[-1]["shape"], flush=True)
    (OUT / "calibration.json").write_text(json.dumps(rows, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
