"""Fixed-version pixel-only spreadsheet reader; templates are generic glyph vocabulary."""

import hashlib
import json
import re
import time
from pathlib import Path
import cv2
import numpy as np
from .contracts import DOMAINS, FIELDS, valid_rows
from .host import Sheet, ROOT, rgb_sha
from miniwob_lab.vision import Vision

HERE = Path(__file__).resolve().parent
REG = HERE / "pixel-templates.json"
# Coordinates calibrated from actual screenshot of the upstream grid, not DOM.
X0, Y0, DX, DY = 81, 173, 108, 40
HX0, HX1 = 837, 978


def source_cell(f, j, i):
    x = X0 + j * DX
    y = Y0 + i * DY
    return f[y + 5 : y + DY - 4, x + 7 : x + DX - 7]


def result_cell(f, i):
    y = Y0 + i * DY
    return f[y + 5 : y + DY - 4, HX0 + 6 : HX1 - 7]


def ink(a):
    m = np.max(a, axis=2) < 125
    if not m.any():
        return None
    ys, xs = np.where(m)
    q = m[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
    return (
        str(q.shape[0])
        + "x"
        + str(q.shape[1])
        + ":"
        + hashlib.sha256(np.packbits(q).tobytes()).hexdigest()
    )


def anchor(f):
    return rgb_sha(f[99:171, 82:835])


def source_digest(f):
    return hashlib.sha256(
        b"".join(source_cell(f, j, i).tobytes() for i in range(8) for j in range(7))
    ).hexdigest()


def calibrate(label):
    # Entire predetermined field vocabulary, NOT study rows or answers.
    where = ROOT / "proof/sheet-calibration" / label
    template = {f: {} for f in FIELDS}
    seen = {f: set() for f in FIELDS}
    anchors = set()
    for k in range(5):
        rows = [
            [DOMAINS[f][(i + 8 * k) % len(DOMAINS[f])] for f in FIELDS]
            for i in range(8)
        ]
        with Sheet(rows, where / f"vocab{k + 1}") as e:
            f = e.capture("calibration-screen")
            anchors.add(anchor(f))
            for i, row in enumerate(rows):
                for j, value in enumerate(row):
                    field = FIELDS[j]
                    h = ink(source_cell(f, j, i))
                    if not h:
                        raise RuntimeError("blank calibration glyph")
                    if h in template[field] and template[field][h] != value:
                        raise RuntimeError("ambiguous pixel glyph")
                    template[field][h] = value
                    seen[field].add(value)
    assert len(anchors) == 1 and all(seen[f] == set(DOMAINS[f]) for f in FIELDS)
    if REG.exists():
        raise RuntimeError("template registration exists")
    data = {
        "scope": "actual separate generic vocabulary screenshots; all admitted field values; no task rows/answers",
        "anchor": next(iter(anchors)),
        "bounds": {"source": [X0, Y0, DX, DY], "output": [HX0, HX1]},
        "templates": template,
        "covered": {f: len(s) for f, s in seen.items()},
    }
    REG.write_text(json.dumps(data, indent=2), encoding="utf8")
    print("calibrated", data["covered"], flush=True)


class Reader:
    def __init__(self):
        self.data = json.loads(REG.read_text(encoding="utf8"))
        self.ocr = None

    def check(self, f):
        if f.shape != (720, 1200, 3) or anchor(f) != self.data["anchor"]:
            raise RuntimeError("unmatched visible column/header anchor")

    def read(self, f):
        self.check(f)
        t = time.perf_counter()
        rows = []
        for i in range(8):
            row = []
            for j, field in enumerate(FIELDS):
                token = ink(source_cell(f, j, i))
                value = self.data["templates"][field].get(token)
                if value is None:
                    raise RuntimeError("unknown visible glyph at row/column")
                row.append(value)
            rows.append(row)
        valid_rows(rows)
        return rows, 1000 * (time.perf_counter() - t)

    def blank(self, f, i):
        return ink(result_cell(f, i)) is None

    def number(self, f, i):
        self.check(f)
        crop = result_cell(f, i)
        if ink(crop) is None:
            return None
        if self.ocr is None:
            self.ocr = Vision().ocr
        up = cv2.resize(crop, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
        res = self.ocr(
            cv2.cvtColor(up, cv2.COLOR_RGB2BGR),
            use_det=False,
            use_cls=False,
            use_rec=True,
        )
        if not res.txts or len(res.txts) != 1 or float(res.scores[0]) < 0.82:
            raise RuntimeError("output numeral not confidently visible")
        s = res.txts[0].strip()
        if not re.fullmatch(r"[0-9]+(?:\.[0-9]{1,2})?", s):
            raise RuntimeError("non-numeric visible result")
        return float(s) if "." in s else int(s)

    def selection(self, f, i):
        # Visible black outline around the selected editable result cell.
        self.check(f)
        y = Y0 + i * DY
        horizontal = (np.max(f[y : y + 2, HX0 + 2 : HX1 - 3], axis=2) < 65).mean()
        vertical = (np.max(f[y + 3 : y + 30, HX0 : HX0 + 2], axis=2) < 65).mean()
        return horizontal > 0.35 and vertical > 0.35


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--calibrate", required=True)
    a = p.parse_args()
    if not a.calibrate.isalnum():
        p.error("use new alphanumeric label")
    calibrate(a.calibrate)
