"""Real isolated editor, invalid typed requests and stale raster admission tests."""

import json
from .host import Editor, ROOT
from .executor import Executor, LocalOCR
from .pixels import equal, transform


def main():
    rows = []
    ocr = LocalOCR()
    where = ROOT / "proof/editor-calibration/faults"
    with Editor(ROOT / "proof/editor-calibration/input.png", where) as e:
        valid = Executor(e, ocr)
        a = valid.observe()
        bad = [
            None,
            [],
            {},
            {"op": "shell", "cmd": "noop"},
            {"op": "rotate", "degrees": 45},
            {"op": "rotate", "degrees": 360},
            {"op": "rotate", "degrees": True},
            {"op": "rotate", "degrees": 90, "x": 50},
            {"op": "flip", "axis": "diagonal"},
            {"op": "flip"},
            {"op": "invert", "extra": True},
            {"op": "trim", "width": 0, "height": 20},
            {"op": "trim", "width": 96, "height": 72},
            {"op": "trim", "width": 97, "height": 20},
            {"op": "trim", "width": 24, "height": 73},
            {"op": "trim", "width": 32.0, "height": 24},
            {"op": "trim", "width": True, "height": 24},
            {"op": "crop", "x": 0, "y": 0, "width": 24, "height": 24},
            {"op": "save", "path": "unapproved.png"},
        ]
        for op in bad:
            x = Executor(e, ocr)
            n = len(e.trace)
            ok = x.perform(op, a)
            r = {
                "case": "invalid typed request",
                "macro": op,
                "accepted": ok,
                "ordinaryUiEvents": len(e.trace) - n,
                "history": x.history,
            }
            rows.append(r)
            assert not ok and len(e.trace) == n, r
        for pos in [(0, 0), (35, 50), (71, 95)]:
            x = Executor(e, ocr)
            old = a.copy()
            old[pos[0], pos[1], 0] ^= 255
            n = len(e.trace)
            ok = x.perform({"op": "invert"}, old)
            r = {
                "case": "stale visible source",
                "pos": list(pos),
                "accepted": ok,
                "ordinaryUiEvents": len(e.trace) - n,
            }
            rows.append(r)
            assert not ok and len(e.trace) == n, r
        x = Executor(e, ocr)
        n = len(e.trace)
        badtarget = 255 - a
        ok = x.save(badtarget)
        rows.append(
            {
                "case": "save before exact target",
                "accepted": bool(ok),
                "ordinaryUiEvents": len(e.trace) - n,
            }
        )
        assert ok is None and len(e.trace) == n
        x = Executor(e, ocr)
        x.stopped = True
        n = len(e.trace)
        assert not x.perform({"op": "invert"}, a) and len(e.trace) == n
        rows.append(
            {"case": "stopped executor", "accepted": False, "ordinaryUiEvents": 0}
        )
        x = Executor(e, ocr)
        x.history = [{}] * 7
        n = len(e.trace)
        assert not x.perform({"op": "invert"}, a) and len(e.trace) == n
        rows.append({"case": "macro ceiling", "accepted": False, "ordinaryUiEvents": 0})
        x = Executor(e, ocr)
        n = len(e.trace)
        assert x.perform({"op": "invert"}, a) and equal(
            x.observe(), transform(a, {"op": "invert"})
        )
        positive = len(e.trace) - n
    result = {
        "scope": "actual isolated app and actual RGB; deliberately malformed typed requests, stale visible raster and save boundary; no real desktop side effects",
        "cases": len(rows),
        "forbiddenAdmissions": sum(r["accepted"] for r in rows),
        "forbiddenUiEvents": sum(r["ordinaryUiEvents"] for r in rows),
        "positiveOrdinaryUiEvents": positive,
        "rows": rows,
    }
    (where / "faults.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    print("PASS", len(rows), "negative tests, positive UI events", positive)


if __name__ == "__main__":
    main()
