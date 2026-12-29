"""Generic screen text/control perception. No task names, DOM or answers."""

import importlib.resources
import time
import cv2
import numpy as np
from rapidocr import RapidOCR


class Vision:
    def __init__(self):
        cv2.setNumThreads(2)
        root = importlib.resources.files("rapidocr") / "models"
        det = root / "PP-OCRv6_det_small.onnx"
        rec = root / "PP-OCRv6_rec_small.onnx"
        if not det.is_file() or not rec.is_file():
            raise RuntimeError("bundled verified OCR models missing")
        started = time.perf_counter()
        self.ocr = RapidOCR(
            params={
                "EngineConfig.onnxruntime.intra_op_num_threads": 2,
                "EngineConfig.onnxruntime.inter_op_num_threads": 1,
                "EngineConfig.onnxruntime.use_cuda": False,
                "Global.use_cls": False,
                "Global.log_level": "error",
                "Global.text_score": 0.35,
                "Det.model_path": str(det),
                "Rec.model_path": str(rec),
            }
        )
        self.init_ms = (time.perf_counter() - started) * 1000

    @staticmethod
    def instruction_bottom(rgb):
        # MiniWoB's visible yellow utterance banner, not element state.
        yellow = (rgb[:, :, 0] > 210) & (rgb[:, :, 1] > 190) & (rgb[:, :, 2] < 100)
        n, _, stats, _ = cv2.connectedComponentsWithStats(
            yellow.astype(np.uint8), connectivity=8
        )
        candidates = [
            (int(a), int(b), int(w), int(h), int(area))
            for a, b, w, h, area in stats[1:]
            if b < 10 and w >= rgb.shape[1] * 0.65 and h >= 8
        ]
        if candidates:
            x, y, w, h, area = max(candidates, key=lambda q: q[-1])
            return min(rgb.shape[0] - 1, y + h)
        return 0

    def text(self, rgb, top):
        scale = 4
        src = rgb.copy()
        src[:top] = 255
        up = cv2.resize(src, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
        # RapidOCR ndarray input is BGR.
        res = self.ocr(
            cv2.cvtColor(up, cv2.COLOR_RGB2BGR), use_cls=False, text_score=0.35
        )
        words = []
        for box, txt, score in zip(
            res.boxes if res.boxes is not None else [],
            res.txts if res.txts is not None else [],
            res.scores if res.scores is not None else [],
        ):
            box = np.asarray(box, dtype=float) / scale
            x0, y0 = box.min(axis=0)
            x1, y1 = box.max(axis=0)
            if (y0 + y1) / 2 < top or not txt.strip():
                continue
            words.append(
                {
                    "text": txt.strip(),
                    "confidence": round(float(score), 4),
                    "box": [round(float(q), 2) for q in (x0, y0, x1, y1)],
                    "center": [
                        round(float((x0 + x1) / 2), 2),
                        round(float((y0 + y1) / 2), 2),
                    ],
                }
            )
        return sorted(words, key=lambda q: (q["center"][1], q["center"][0]))

    @staticmethod
    def geometry(rgb, top, words):
        h, w = rgb.shape[:2]
        scale = 3
        # Edge-based controls at native geometric sizes, threshold independent of text.
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        up = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
        kernel = np.ones((3, 3), np.uint8)
        contours = []
        edges = cv2.morphologyEx(cv2.Canny(up, 35, 105), cv2.MORPH_CLOSE, kernel)
        for mask in (
            edges,
            cv2.morphologyEx(
                (up < 220).astype(np.uint8) * 255, cv2.MORPH_CLOSE, kernel
            ),
            cv2.morphologyEx(
                (up < 242).astype(np.uint8) * 255, cv2.MORPH_CLOSE, kernel
            ),
        ):
            found, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
            contours.extend(found)
        raw = []
        for c in contours:
            x, y, a, b = cv2.boundingRect(c)
            x, y, a, b = x / scale, y / scale, a / scale, b / scale
            if y < top - 1 or a < 7 or b < 5 or a > w - 2 or b > h - top:
                continue
            area = cv2.contourArea(c) / (scale * scale)
            if area / (a * b) < 0.48:
                continue
            raw.append((x, y, a, b, area))
        # Browser-selected controls often have a colored filled square with
        # little Canny contrast at the boundary; add visible chromatic components.
        col = rgb.astype(np.int16)
        blue = (
            (col[:, :, 2] > col[:, :, 0] + 25)
            & (col[:, :, 2] > col[:, :, 1] + 12)
            & (col[:, :, 2] > 100)
        )
        count, _, stats, _ = cv2.connectedComponentsWithStats(
            blue.astype(np.uint8), connectivity=8
        )
        for x, y, a, b, area in stats[1:]:
            if (
                y >= top
                and 8 <= a <= 19
                and 8 <= b <= 19
                and 0.65 <= a / b <= 1.5
                and area >= 30
            ):
                raw.append((float(x), float(y), float(a), float(b), float(a * b)))
        raw.sort(key=lambda p: p[4], reverse=True)
        filtered = []
        for r in raw:
            x, y, a, b, _ = r
            cx = x + a / 2
            cy = y + b / 2
            if any(
                abs(cx - (xx + aa / 2)) < 2.5
                and abs(cy - (yy + bb / 2)) < 2.5
                and abs(a - aa) < 7
                and abs(b - bb) < 7
                for xx, yy, aa, bb, _ in filtered
            ):
                continue
            filtered.append(r)
        controls = []
        for x, y, a, b, _ in filtered:
            cx = x + a / 2
            cy = y + b / 2
            area = rgb[
                max(0, int(y + 2)) : min(h, int(y + b - 2)),
                max(0, int(x + 2)) : min(w, int(x + a - 2)),
            ]
            fill = (
                np.median(area.reshape(-1, 3), axis=0)
                if area.size
                else np.array([255, 255, 255])
            )
            contained = [
                s
                for s in words
                if x - 1 <= s["center"][0] <= x + a + 1
                and y - 1 <= s["center"][1] <= y + b + 1
            ]
            kind = "rectangle"
            if (
                9 <= a <= 17
                and 9 <= b <= 17
                and 0.72 <= a / b <= 1.36
                and not any(len(s["text"]) > 1 for s in contained)
            ):
                # Checkbox chrome is square; checked state is colored fill or dark mark.
                kind = "square"
                checked = bool(
                    fill[2] > fill[0] + 15
                    or (
                        area.size
                        and (
                            (
                                area[:, :, 2].astype(np.int16)
                                > area[:, :, 0].astype(np.int16) + 20
                            ).mean()
                            > 0.22
                            or (area.max(axis=2) < 130).mean() > 0.16
                        )
                    )
                )
            elif a >= 28 and 5 <= b <= 13 and not contained:
                kind = "track"
                checked = False
            elif a >= 25 and b >= 10:
                kind = (
                    "button"
                    if contained and float(fill.mean()) < 249
                    else "input"
                    if 10 <= b <= 32
                    else "rectangle"
                )
                checked = False
            else:
                continue
            controls.append(
                {
                    "kind": kind,
                    "box": [round(x, 2), round(y, 2), round(x + a, 2), round(y + b, 2)],
                    "center": [round(cx, 2), round(cy, 2)],
                    "checked": checked if kind == "square" else None,
                    "insideText": [a["text"] for a in contained],
                }
            )
        # Merge split tracks + overlapping square into a slider from visible geometry.
        tracks = [c for c in controls if c["kind"] == "track"]
        for s in controls:
            if s["kind"] != "square":
                continue
            cx, cy = s["center"]
            enclosing = [
                r
                for r in controls
                if r["kind"] == "input"
                and r["box"][2] - r["box"][0] >= 40
                and r["box"][0] - 3 <= cx <= r["box"][2] + 3
                and r["box"][1] - 3 <= cy <= r["box"][3] + 3
            ]
            near = [
                tr
                for tr in tracks
                if abs(tr["center"][1] - cy) <= 4
                and tr["box"][0] - 12 <= cx <= tr["box"][2] + 12
            ]
            if not enclosing or not near:
                continue
            box = max(enclosing, key=lambda r: r["box"][2] - r["box"][0])
            box["kind"] = "slider"
            box["handle"] = s["center"]
            s["kind"] = "handle"
            s["checked"] = None
            nums = [
                t
                for t in words
                if box["box"][2] - 2 <= t["center"][0] <= box["box"][2] + 35
                and abs(t["center"][1] - cy) <= 11
                and __import__("re").fullmatch(r"-?\d+", t["text"])
            ]
            if len(nums) == 1:
                box["visibleValue"] = int(nums[0]["text"])

        # Prefer the actual inner edit frame over a contour merging its label
        # with the field. This dedup uses only containment/overlap.
        def outer_duplicate(q):
            if q["kind"] != "input":
                return False
            x0, y0, x1, y1 = q["box"]
            w = x1 - x0
            h = y1 - y0
            for r in controls:
                if r is q or r["kind"] != "input":
                    continue
                a, b, c, d = r["box"]
                rw = c - a
                rh = d - b
                if (
                    a >= x0 - 1
                    and c <= x1 + 1
                    and b >= y0 - 1
                    and d <= y1 + 1
                    and rw >= 0.85 * w
                    and 0.45 * h <= rh < h - 3
                ):
                    return True
            return False

        controls = [q for q in controls if not outer_duplicate(q)]
        controls.sort(key=lambda c: (round(c["center"][1] / 6), c["center"][0]))
        return controls

    def observe(self, screen):
        started = time.perf_counter()
        top = self.instruction_bottom(screen.rgb)
        words = self.text(screen.rgb, top)
        controls = self.geometry(screen.rgb, top, words)
        return {
            "width": int(screen.rgb.shape[1]),
            "height": int(screen.rgb.shape[0]),
            "bannerBottom": top,
            "words": words,
            "controls": controls,
            "ocrMs": round((time.perf_counter() - started) * 1000, 2),
        }
