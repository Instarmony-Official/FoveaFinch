"""Trusted visible packet capture, before any comparison outcomes."""

from pathlib import Path
import json, shutil
from PIL import Image
import numpy as np
from .host import Editor, ROOT
from .pixels import Anchors, canvas, equal, digest

HERE = Path(__file__).resolve().parent
OUT = ROOT / "proof/editor-author"


def main():
    OUT.mkdir(exist_ok=False, parents=True)
    reg = json.loads((HERE / "registration.json").read_text())
    a = Anchors()
    rows = []
    for j in reg["rows"]:
        task = j["id"]
        src = HERE / "tasks" / task
        d = OUT / task
        with Editor(src / "input.png", d) as e:
            f = e.capture("initial-screen")
            p = canvas(f, a)
            fixture = np.array(Image.open(src / "input.png").convert("RGB"))
            # Trusted fixture load check only; policies get p from screenshot.
            if not equal(p, fixture):
                raise RuntimeError("visible fixture not exact")
            Image.fromarray(p).save(d / "observed-canvas.png")
            shutil.copyfile(src / "reference.png", d / "visible-reference.png")
            (d / "mission.txt").write_text(j["mission"], encoding="utf8")
            rows.append(
                {
                    "id": task,
                    "observedShape": list(p.shape[:2]),
                    "observedHash": digest(p),
                    "nonLocalRequestsBlocked": e.blocked,
                }
            )
            print(task, p.shape, e.blocked, flush=True)
    (OUT / "manifest.json").write_text(json.dumps(rows, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
