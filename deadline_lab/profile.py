"""Original adapter diagnostic only, development observations; no task scoring."""

import json
import time
from pathlib import Path
from PIL import Image
from miniwob_lab.vision import Vision
from miniwob_lab.executor import Executor
from .harness import Task, measure_browser

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "proof/deadline-profile"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    v = Vision()
    rows = []
    for family, seed in [
        ("click-button", 101),
        ("enter-text", 101),
        ("click-checkboxes-transfer", 202),
        ("form-sequence", 202),
    ]:
        with measure_browser() as timing, Task(family, seed) as e:
            x = Executor(e, v)
            f, view = x.snapshot()
            Image.fromarray(f.rgb).save(OUT / f"{family}-{seed}.png")
            initial = f.utterance
            for _ in range(3):
                if not x.poll():
                    break
                x.snapshot()
            row = {
                "task": family,
                "seed": seed,
                "utterance": initial,
                "clock": e.timer_ms,
                "browserTiming": timing,
                "trace": e.result(),
                "views": x.views,
                "ocrMs": x.ocr_ms,
            }
            rows.append(row)
            print(
                family,
                initial,
                [q["durationMs"] for q in row["trace"]["inputs"]],
                view["ocrMs"],
                flush=True,
            )
    data = {"development": True, "initMs": v.init_ms, "rows": rows}
    (OUT / "profile.json").write_text(json.dumps(data, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
