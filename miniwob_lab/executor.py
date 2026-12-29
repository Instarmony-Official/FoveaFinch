"""Pure RGB + ordinary input resolver used identically by both coordination modes."""

import hashlib
import time
import numpy as np
from .tickets import valid


def folded(s):
    return s.translate(
        str.maketrans({"l": "1", "I": "1", "i": "1", "O": "0", "o": "0"})
    ).casefold()


def distance(a, b):
    old = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, y in enumerate(b, 1):
            cur[j] = min(cur[j - 1] + 1, old[j] + 1, old[j - 1] + (x != y))
        old = cur
    return old[-1]


def find_word(words, label):
    if not words:
        return None
    for kind, fn in (
        ("exact", lambda a: a == label),
        ("case", lambda a: a.casefold() == label.casefold()),
        ("confusable", lambda a: folded(a) == folded(label)),
    ):
        hits = [q for q in words if fn(q["text"])]
        if len(hits) == 1:
            return hits[0], kind
        if len(hits) > 1:
            return None
    fuzzy = sorted(
        (distance(folded(w["text"]), folded(label)), i, w) for i, w in enumerate(words)
    )
    if (
        len(label) >= 5
        and fuzzy
        and fuzzy[0][0] <= 1
        and (len(fuzzy) == 1 or fuzzy[1][0] >= fuzzy[0][0] + 2)
    ):
        return fuzzy[0][2], "unique-edit"
    return None


def inside(pt, box, tol=0):
    return (
        box[0] - tol <= pt[0] <= box[2] + tol and box[1] - tol <= pt[1] <= box[3] + tol
    )


def checkbox_words(view):
    pairs = []
    for c in view["controls"]:
        if c["kind"] != "square":
            continue
        x, y = c["center"]
        near = [
            w
            for w in view["words"]
            if w["box"][0] >= x + 4
            and 0 < w["box"][0] - x <= 80
            and abs(w["center"][1] - y) <= 7
        ]
        if not near:
            continue
        near.sort(key=lambda w: abs(w["box"][0] - x) + 2 * abs(w["center"][1] - y))
        pairs.append((near[0], c))
    return pairs


class Executor:
    def __init__(self, task, vision, max_primitives=25, max_noops=80):
        self.task = task
        self.vision = vision
        self.max_primitives = max_primitives
        self.max_noops = max_noops
        self.primitives = 0
        self.noops = 0
        self.history = []
        self.views = []
        self.screens = []
        self.ocr_ms = 0
        self.cached = None
        self.last_input_box = None

    def snapshot(self):
        f = self.task.observe()
        digest = hashlib.sha256(f.rgb.tobytes()).hexdigest()
        if self.cached and self.cached[0] == digest:
            view = {**self.cached[1], "ocrMs": 0, "cacheHit": True}
        else:
            view = self.vision.observe(f)
            view["cacheHit"] = False
            self.cached = (digest, view)
        self.ocr_ms += view["ocrMs"]
        self.views.append(
            {
                "atMs": round((time.perf_counter() - self.task.start) * 1000, 2),
                "hash": digest,
                "view": view,
            }
        )
        return f, view

    def advance(self, op, arg=None):
        if self.task.finished:
            return False
        if op == "none":
            if self.noops >= self.max_noops:
                raise RuntimeError("poll budget")
            self.noops += 1
        else:
            if self.primitives >= self.max_primitives:
                raise RuntimeError("primitive budget")
            self.primitives += 1
        f, done = self.task.step(op, arg)
        self.screens.append(
            (round((time.perf_counter() - self.task.start) * 1000, 2), f.rgb.copy(), op)
        )
        return not done

    def poll(self):
        return self.advance("none")

    def click_fresh(self, frame, view, point, box):
        # Poll the real current pixels after OCR/model waits to respect the official timer.
        if not self.poll():
            return False
        current = self.task.observe()
        h, w = current.rgb.shape[:2]
        x, y = point
        if not (0 <= x < w and view["bannerBottom"] <= y < h):
            return False
        x0, y0, x1, y1 = [int(round(k)) for k in box]
        x0 = max(0, x0 - 1)
        y0 = max(view["bannerBottom"], y0 - 1)
        x1 = min(w, x1 + 1)
        y1 = min(h, y1 + 1)
        patch = frame.rgb[y0:y1, x0:x1].astype(np.float32)
        fresh = current.rgb[y0:y1, x0:x1].astype(np.float32)
        if (
            patch.size == 0
            or fresh.shape != patch.shape
            or float(np.mean(abs(fresh - patch))) > 12
        ):
            return False
        self.advance("click", [float(x), float(y)])
        return True

    def locate_check(self, view, t):
        if "index" in t:
            squares = [s for s in view["controls"] if s["kind"] == "square"]
            squares.sort(key=lambda s: (round(s["center"][1] / 6), s["center"][0]))
            return (
                (squares[t["index"] - 1], "ordinal")
                if len(squares) >= t["index"]
                else None
            )
        pairs = checkbox_words(view)
        hit = find_word([w for w, c in pairs], t["label"])
        if hit is None:
            return None
        word, method = hit
        selected = [c for w, c in pairs if w is word]
        return (selected[0], method) if len(selected) == 1 else None

    def handle_check(self, t):
        for attempt in range(4):
            if self.task.finished:
                return False, "terminal"
            f, v = self.snapshot()
            loc = self.locate_check(v, t)
            if loc:
                c, method = loc
                if c["checked"]:
                    return True, "already checked " + method
                if not self.click_fresh(f, v, c["center"], c["box"]):
                    continue
                if self.task.finished:
                    return True, "terminal after check"
                _, nv = self.snapshot()
                post = self.locate_check(nv, t)
                if post and post[0]["checked"]:
                    return True, "visible checked " + method
                return False, "checkbox state not visually verified"
            if "index" in t:
                return False, "ordinal not visibly bound"
            if attempt >= 3:
                return False, "label absent or ambiguous"
            # General bounded search by visible content scroll; no DOM or answer source.
            if not self.advance(
                "scroll_down", [float(v["width"] * 0.5), float(v["height"] * 0.75)]
            ):
                return False, "terminal while scroll"
        return False, "unresolved"

    def handle_click(self, t):
        for _ in range(3):
            if self.task.finished:
                return False, "terminal"
            f, v = self.snapshot()
            if t["op"] == "point":
                pt = [t["x"], t["y"]]
                boxes = [
                    q["box"] for q in v["controls"] + v["words"] if inside(pt, q["box"])
                ]
                if len(boxes) == 0:
                    return False, "point not visibly bound"
                box = min(boxes, key=lambda x: (x[2] - x[0]) * (x[3] - x[1]))
            else:
                match = find_word(v["words"], t["text"])
                if not match:
                    if not self.advance(
                        "scroll_down",
                        [float(v["width"] * 0.5), float(v["height"] * 0.75)],
                    ):
                        return False, "terminal while scroll"
                    continue
                word, method = match
                pt = word["center"]
                box = word["box"]
                buttons = [
                    q
                    for q in v["controls"]
                    if q["kind"] == "button" and inside(pt, q["box"])
                ]
                if len(buttons) == 1:
                    box = buttons[0]["box"]
                    pt = buttons[0]["center"]
            if self.click_fresh(f, v, pt, box):
                return (
                    True,
                    "clicked visible target; terminal"
                    if self.task.finished
                    else "clicked visible target",
                )
        return False, "unresolved or pixels changed"

    def input_control(self, view, label):
        inputs = [q for q in view["controls"] if q["kind"] == "input"]
        if not label:
            if len(inputs) == 1:
                return inputs[0]
            if self.last_input_box:
                x0, y0, x1, y1 = self.last_input_box
                close = [
                    q
                    for q in inputs
                    if max(abs(a - b) for a, b in zip(q["box"], self.last_input_box))
                    <= 4
                ]
                if len(close) == 1:
                    return close[0]
            return None
        hit = find_word(view["words"], label)
        if not hit:
            return None
        w, _ = hit
        x, y = w["center"]
        ranked = sorted(
            (
                (abs(q["center"][1] - y) * 1.7 + abs(q["center"][0] - x), i, q)
                for i, q in enumerate(inputs)
                if abs(q["center"][1] - y) < 36
            ),
            key=lambda z: z[0],
        )
        return (
            ranked[0][2]
            if ranked and (len(ranked) == 1 or ranked[1][0] - ranked[0][0] > 8)
            else None
        )

    def handle_fill(self, t):
        f, v = self.snapshot()
        c = self.input_control(v, t["label"])
        if not c or not self.click_fresh(f, v, c["center"], c["box"]):
            return False, "input not visibly unique"
        self.last_input_box = c["box"]
        if self.task.finished:
            return False, "terminal"
        if not self.advance("key", "C-a"):
            return False, "terminal"
        if not self.advance("type", t["text"]):
            return True, "terminal after type"
        # Verify the text in the visible field; do not read DOM input value.
        _, nv = self.snapshot()
        visible = [w for w in nv["words"] if inside(w["center"], c["box"], 2)]
        hit = find_word(visible, t["text"])
        return (
            (True, "typed text visually recognized")
            if hit
            else (False, "typed text could not be visually verified")
        )

    def handle_choose(self, t):
        deadline = time.monotonic() + 3.0
        while time.monotonic() < deadline and not self.task.finished:
            f, v = self.snapshot()
            field = self.input_control(v, "")
            if field is None:
                return False, "input/options not visibly anchored"
            box = field["box"]
            choices = [
                w
                for w in v["words"]
                if w["center"][1] > box[3] + 1
                and w["center"][1] < box[3] + 110
                and abs(w["center"][0] - (box[0] + box[2]) / 2)
                < max(50, box[2] - box[0])
                and w["text"].casefold().startswith(t["prefix"].casefold())
                and w["text"].casefold().endswith(t["suffix"].casefold())
            ]
            if choices:
                w = sorted(choices, key=lambda q: q["center"][1])[0]
                if self.click_fresh(f, v, w["center"], w["box"]):
                    return True, "selected matching visible option"
            time.sleep(0.15)
            if not self.poll():
                return False, "terminal while waiting"
        return False, "no matching option visibly recognized"

    @staticmethod
    def slider(view):
        ss = [
            q
            for q in view["controls"]
            if q["kind"] == "slider" and "visibleValue" in q and "handle" in q
        ]
        return ss[0] if len(ss) == 1 else None

    def handle_slider(self, t):
        f, v = self.snapshot()
        c = self.slider(v)
        if c is None:
            return False, "unique slider/value not visible"
        want = t["value"]
        if c["visibleValue"] == want:
            return True, "slider already at goal"
        pt = c["handle"]
        box = [pt[0] - 8, pt[1] - 8, pt[0] + 8, pt[1] + 8]
        if not self.click_fresh(f, v, pt, box) or self.task.finished:
            return False, "slider handle stale"
        _, nv = self.snapshot()
        cur = self.slider(nv)
        if cur is None:
            return False, "slider number unreadable after focus"
        value = cur["visibleValue"]
        if value == want:
            return True, "slider at goal"
        key = "<ArrowRight>" if want > value else "<ArrowLeft>"
        if not self.advance("key", key):
            return False, "terminal on first adjustment"
        _, nv = self.snapshot()
        new = self.slider(nv)
        if new is None:
            return False, "slider number unreadable after adjustment"
        delta = new["visibleValue"] - value
        if delta == 0 or (want - value) * delta <= 0:
            return False, "slider not progressing"
        rest = want - new["visibleValue"]
        if rest == 0:
            return True, "slider value verified"
        if rest % delta != 0 or not 0 <= rest // delta <= 18:
            return False, "slider step cannot reach value safely"
        for _ in range(rest // delta):
            if not self.advance("key", key):
                return False, "terminal during slider adjustment"
        _, nv = self.snapshot()
        end = self.slider(nv)
        return (
            (True, "visible slider goal reached")
            if end and end["visibleValue"] == want
            else (False, "slider final value mismatch")
        )

    def execute(self, ticket):
        t = valid(ticket)
        if t is None or self.task.finished:
            return False, "invalid ticket or terminal"
        before = time.perf_counter()
        n = self.primitives
        try:
            op = t["op"]
            if op == "check":
                ok, note = self.handle_check(t)
            elif op in ("click", "point"):
                ok, note = self.handle_click(t)
            elif op == "fill":
                ok, note = self.handle_fill(t)
            elif op == "choose":
                ok, note = self.handle_choose(t)
            elif op == "slider":
                ok, note = self.handle_slider(t)
            elif op == "press":
                ok = self.poll() and self.advance("key", t["key"])
                note = "permitted key"
            elif op == "scroll":
                v = self.snapshot()[1]
                ok = self.advance(
                    "scroll_" + t["direction"], [v["width"] * 0.5, v["height"] * 0.75]
                )
                note = "scroll visual area"
            else:
                time.sleep(0.25)
                ok = self.poll()
                note = "bounded wait"
        except (RuntimeError, ValueError) as e:
            ok = False
            note = str(e)
        self.history.append(
            {
                "ticket": t,
                "ok": bool(ok),
                "note": note,
                "primitiveCount": self.primitives - n,
                "elapsedMs": round((time.perf_counter() - before) * 1000, 2),
            }
        )
        return bool(ok), note
