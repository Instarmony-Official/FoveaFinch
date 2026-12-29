"""Calibration-only execution of every primitive in the independent app."""

import json
from .host import Editor, ROOT
from .executor import Executor, LocalOCR
from .pixels import transform, equal


def main():
    ocr = LocalOCR()
    where = ROOT / "proof/editor-calibration/verified-macros-v4"
    with Editor(ROOT / "proof/editor-calibration/input.png", where) as e:
        x = Executor(e, ocr)
        a = x.observe()
        expected = a.copy()
        ops = [
            {"op": "flip", "axis": "horizontal"},
            {"op": "flip", "axis": "vertical"},
            {"op": "rotate", "degrees": 90},
            {"op": "rotate", "degrees": 180},
            {"op": "rotate", "degrees": 270},
            {"op": "invert"},
            {"op": "trim", "width": 48, "height": 36},
        ]
        for op in ops:
            ok = x.perform(op, a)
            print(op, ok, x.history[-1], flush=True)
            if not ok:
                break
            a = x.observe()
            expected = transform(expected, op)
        path = (
            x.save(expected)
            if equal(a, expected) and len(x.history) == len(ops)
            else None
        )
        out = {
            "history": x.history,
            "trace": e.trace,
            "blockedRequests": e.blocked,
            "download": bool(path),
        }
        if path:
            from PIL import Image
            import numpy as np

            p = np.array(Image.open(path).convert("RGB"))
            out["downloadExact"] = equal(p, expected)
            print("download exact", out["downloadExact"])
        (where / "dev-result.json").write_text(
            json.dumps(out, indent=2), encoding="utf8"
        )


if __name__ == "__main__":
    main()
