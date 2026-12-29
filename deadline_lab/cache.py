"""Deadline observer: cache unchanged crops, recompute geometry/state on fresh RGB."""

from copy import deepcopy
import hashlib
import time
import numpy as np
import cv2
from miniwob_lab.vision import Vision


class CachedVision(Vision):
    def __init__(self):
        super().__init__()
        self.clear()

    def clear(self):
        self.prev = None
        self.stats = []
        self.crops = {}

    def text(self, rgb, top):
        src = rgb.copy()
        src[:top] = 255
        up = cv2.resize(src, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
        res = self.ocr(
            cv2.cvtColor(up, cv2.COLOR_RGB2BGR),
            use_det=True,
            use_cls=False,
            use_rec=True,
            text_score=0.35,
        )
        words = []
        for box, txt, score in zip(
            res.boxes if res.boxes is not None else [],
            res.txts if res.txts is not None else [],
            res.scores if res.scores is not None else [],
        ):
            box = np.asarray(box, dtype=float) / 4
            x0, y0 = box.min(axis=0)
            x1, y1 = box.max(axis=0)
            if (y0 + y1) / 2 < top or not txt.strip():
                continue
            words.append(
                {
                    "text": txt.strip(),
                    "confidence": round(float(score), 4),
                    "box": [round(float(z), 2) for z in (x0, y0, x1, y1)],
                    "center": [
                        round(float((x0 + x1) / 2), 2),
                        round(float((y0 + y1) / 2), 2),
                    ],
                }
            )
        return sorted(words, key=lambda q: (q["center"][1], q["center"][0]))

    def recognize_crop(self, screen, box):
        start = time.perf_counter()
        h, w = screen.rgb.shape[:2]
        x0, y0, x1, y1 = [int(round(q)) for q in box]
        crop = screen.rgb[max(0, y0) : min(h, y1), max(0, x0) : min(w, x1)]
        if min(crop.shape[:2]) < 3:
            return None
        key = (crop.shape, hashlib.sha256(crop.tobytes()).hexdigest())
        if key in self.crops:
            result = self.crops[key]
            mode = "exact-crop-hit"
        else:
            scale = 4
            up = cv2.resize(
                crop, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC
            )
            res = self.ocr(
                cv2.cvtColor(up, cv2.COLOR_RGB2BGR),
                use_det=False,
                use_cls=False,
                use_rec=True,
            )
            result = (
                None
                if not res.txts or len(res.txts) != 1
                else (res.txts[0].strip(), float(res.scores[0]))
            )
            if len(self.crops) >= 128:
                self.crops.clear()
            self.crops[key] = result
            mode = "exact-crop-recognize"
        self.stats.append(
            {
                "cache": mode,
                "ocrMs": (time.perf_counter() - start) * 1000
                if mode != "exact-crop-hit"
                else 0,
                "geometryMs": 0,
                "totalMs": (time.perf_counter() - start) * 1000,
                "sha256": key[1],
            }
        )
        return result

    def observe(self, screen, force_full=False):
        t = time.perf_counter()
        rgb = screen.rgb
        h, w = rgb.shape[:2]
        top = self.instruction_bottom(rgb)
        mode = "full-fallback" if force_full else "full"
        reused = 0
        words = None
        ocr_ms = 0.0
        if self.prev and not force_full:
            old, old_top, old_utterance, old_words, old_controls = self.prev
            if (
                old.shape == rgb.shape
                and old_top == top
                and old_utterance == screen.utterance
            ):
                diff = (old != rgb).any(axis=2)
                if not diff.any():
                    words = deepcopy(old_words)
                    mode = "identical"
                    reused = len(words)
                elif not diff[:top].any():
                    # Known non-text checkbox chrome may change without affecting OCR
                    # labels. Reuse strictly unchanged text crops only when every
                    # changed pixel is inside an identified *unlabelled* square.
                    allowed = np.zeros((h, w), bool)
                    for c in old_controls:
                        if c["kind"] != "square" or c["insideText"]:
                            continue
                        x0, y0, x1, y1 = [int(round(k)) for k in c["box"]]
                        allowed[
                            max(top, y0) : min(h, y1 + 1), max(0, x0) : min(w, x1 + 1)
                        ] = True
                    # Never mask possible text, even a marginal OCR box.
                    for word in old_words:
                        x0, y0, x1, y1 = [int(round(k)) for k in word["box"]]
                        allowed[
                            max(top, y0 - 1) : min(h, y1 + 2),
                            max(0, x0 - 1) : min(w, x1 + 2),
                        ] = False
                    if np.all(allowed[diff]):
                        words = deepcopy(old_words)
                        mode = "chrome-only"
                        reused = len(words)
                    else:
                        # General row-band refresh. Expand changed region and every
                        # previous OCR box intersecting it; retain only unchanged
                        # nonintersecting text crops. Full width avoids cutting a word.
                        ys = np.where(diff)[0]
                        a = max(top, int(ys.min()) - 9)
                        b = min(h, int(ys.max()) + 10)
                        while True:
                            aa, bb = a, b
                            for word in old_words:
                                _, y0, _, y1 = word["box"]
                                if y1 + 3 >= a and y0 - 3 <= b:
                                    a = max(top, min(a, int(y0) - 5))
                                    b = min(h, max(b, int(y1) + 6))
                            if (a, b) == (aa, bb):
                                break
                        if 12 <= b - a <= max(42, int((h - top) * 0.5)):
                            saved = [
                                deepcopy(q)
                                for q in old_words
                                if q["box"][3] + 2 < a or q["box"][1] - 2 > b
                            ]
                            # all outside-band pixels have been compared exactly;
                            # band text is recognized anew. A clipped OCR box falls
                            # back to full frame rather than asserting incomplete text.
                            st = time.perf_counter()
                            local = self.text(rgb[a:b], 0)
                            ocr_ms += (time.perf_counter() - st) * 1000
                            if not any(
                                q["box"][1] < 1 or q["box"][3] > b - a - 1
                                for q in local
                            ):
                                for q in local:
                                    q["box"][1] += a
                                    q["box"][3] += a
                                    q["center"][1] += a
                                words = sorted(
                                    saved + local,
                                    key=lambda q: (q["center"][1], q["center"][0]),
                                )
                                mode = "dirty-row-band"
                                reused = len(saved)
        if words is None:
            st = time.perf_counter()
            words = self.text(rgb, top)
            ocr_ms += (time.perf_counter() - st) * 1000
        st = time.perf_counter()
        controls = self.geometry(rgb, top, words)
        geom = (time.perf_counter() - st) * 1000
        self.prev = (
            rgb.copy(),
            top,
            screen.utterance,
            deepcopy(words),
            deepcopy(controls),
        )
        total = (time.perf_counter() - t) * 1000
        self.stats.append(
            {
                "cache": mode,
                "reusedWords": reused,
                "ocrMs": ocr_ms,
                "geometryMs": geom,
                "totalMs": total,
                "sha256": hashlib.sha256(rgb.tobytes()).hexdigest(),
            }
        )
        return {
            "width": w,
            "height": h,
            "bannerBottom": top,
            "words": words,
            "controls": controls,
            "ocrMs": total,
            "cache": mode,
        }
