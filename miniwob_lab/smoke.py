"""Inspect only RGB and natural language on development seeds; no evaluation task data."""

import json
from PIL import Image
from .env import LocalTask, ROOT

OUT = ROOT / "proof/miniwob-dev"


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    rows = []
    for task in (
        "click-test-2",
        "click-checkboxes-transfer",
        "form-sequence",
        "use-autocomplete",
    ):
        with LocalTask(task, 101, "train", False) as e:
            f = e.observe()
            Image.fromarray(f.rgb).resize(
                (f.rgb.shape[1] * 4, f.rgb.shape[0] * 4)
            ).save(OUT / (task + "-101.png"))
            print(
                task, f.utterance, f.rgb.shape, "official timer", e.timer_ms, flush=True
            )
            # Ordinary no-op tests upstream step. No hidden-state queries or labels.
            e.step("none")
            rows.append(
                {"utterance": f.utterance, "shape": list(f.rgb.shape), **e.result()}
            )
    (OUT / "smoke.json").write_text(json.dumps(rows, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
