"""One shared verified visible editor executor for all planning strategies."""

import time
import numpy as np
import cv2
from miniwob_lab.vision import Vision
from .pixels import Anchors, canvas, op_valid, transform, digest, equal


class LocalOCR:
    def __init__(self):
        self.ocr = Vision().ocr

    def digits(self, rgb, box):
        x0, y0, x1, y1 = box
        p = rgb[y0:y1, x0:x1]
        up = cv2.resize(p, None, fx=5, fy=5, interpolation=cv2.INTER_CUBIC)
        r = self.ocr(
            cv2.cvtColor(up, cv2.COLOR_RGB2BGR),
            use_det=False,
            use_cls=False,
            use_rec=True,
        )
        if not r.txts or len(r.txts) != 1 or float(r.scores[0]) < 0.74:
            return None
        s = r.txts[0].strip()
        return int(s) if s.isdecimal() else None


class Executor:
    def __init__(self, e, ocr):
        self.e = e
        self.ocr = ocr
        self.anchors = Anchors()
        self.history = []
        self.start = time.perf_counter()
        self.stopped = False

    def observe(self):
        return canvas(self.e.frame(), self.anchors)

    def bound_click(self, anchor, x, y):
        self.anchors.assert_anchor(self.e.frame(), anchor, 0.90)
        self.e.click(x, y)

    def image_row(self, anchor, y):
        self.bound_click("classic-image", 115, 10)
        self.bound_click(anchor, 145, y)

    def radio(self, x, y):
        p = self.e.frame()[y - 2 : y + 3, x - 2 : x + 3]
        if int(np.all(p < 40, axis=2).sum()) < 4:
            raise RuntimeError("visible radio selection not confirmed")

    def perform(self, o, a):
        if self.stopped or len(self.history) >= 7:
            return False
        start = time.perf_counter()
        record = {
            "macro": o,
            "beforeShape": list(a.shape[:2]),
            "beforeSha": digest(a),
            "atMs": (start - self.start) * 1000,
        }
        try:
            fresh = self.observe()
            if not equal(fresh, a):
                raise RuntimeError("stale observed raster")
            if not op_valid(o, a):
                raise RuntimeError("malformed/out of bounds primitive")
            expected = transform(a, o)
            if o["op"] in ("flip", "rotate"):
                self.image_row("image-flip", 32)
                if o["op"] == "flip":
                    y = 347 if o["axis"] == "horizontal" else 366
                    self.bound_click("flip-title", 377, y)
                    self.radio(377, y)
                else:
                    self.bound_click("flip-title", 377, 385)
                    self.radio(377, 385)
                    y = {90: 402, 180: 420, 270: 438}[o["degrees"]]
                    self.bound_click("flip-title", 407, y)
                    self.radio(407, y)
                self.bound_click("flip-ok", 633, 327)
            elif o["op"] == "invert":
                self.image_row("image-invert", 65)
            elif o["op"] == "trim":
                self.image_row("image-attributes", 82)
                self.bound_click("attributes-units", 410, 350)
                self.e.key("Control+a")
                self.e.text(str(o["width"]))
                self.bound_click("attributes-title", 525, 350)
                self.e.key("Control+a")
                self.e.text(str(o["height"]))
                f = self.e.frame()
                self.anchors.assert_anchor(f, "attributes-units", 0.90)
                w = self.ocr.digits(f, (389, 341, 434, 358))
                h = self.ocr.digits(f, (503, 341, 548, 358))
                record["visibleTypedDimensions"] = [w, h]
                if (w, h) != (o["width"], o["height"]):
                    raise RuntimeError("typed dimensions not visually confirmed")
                self.bound_click("attributes-ok", 655, 279)
            out = self.observe()
            record.update(
                {
                    "expectedSha": digest(expected),
                    "actualSha": digest(out),
                    "actualShape": list(out.shape[:2]),
                    "ok": equal(out, expected),
                }
            )
            self.e.capture(f"macro-{len(self.history) + 1:02}")
            if not record["ok"]:
                raise RuntimeError(
                    "actual canvas differs from expected visible operation"
                )
        except (RuntimeError, ValueError, TimeoutError) as exc:
            record["ok"] = False
            record["reason"] = str(exc)
            self.stopped = True
            try:
                self.e.capture("held-" + str(len(self.history) + 1))
            except Exception:
                pass
        record["elapsedMs"] = (time.perf_counter() - start) * 1000
        self.history.append(record)
        return bool(record["ok"])

    def save(self, target):
        if self.stopped:
            return None
        a = self.observe()
        if not equal(a, target):
            self.stopped = True
            return None
        # Normal Save As uses an isolated disposable filename; recorder only
        # reads the resulting browser download, not the underlying canvas.
        self.anchors.assert_anchor(self.e.frame(), "classic-file", 0.86)
        self.e.key("Control+Shift+s")
        self.anchors.assert_anchor(self.e.frame(), "save-title", 0.90)
        self.bound_click("save-png", 480, 375)  # select visible File name field
        self.e.key("Control+a")
        self.e.text("foveafinch-output")
        f = self.e.capture("save-dialog")
        self.anchors.assert_anchor(f, "save-png", 0.90)
        self.bound_click("save-button", 695, 377)
        return self.e.finish_download()
