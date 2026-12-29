"""Common pixel-bound finite action resolver for both future direct/async modes."""

import time
import re
import numpy as np
from miniwob_lab.executor import checkbox_words, folded, inside, Executor
from .guard import Guard, Lease


def match(words, target):
    # Reject any confusable duplicates. Do not use fuzzy edit-distance rescue.
    conf = [w for w in words if folded(w["text"]) == folded(target)]
    if len(conf) != 1 or conf[0]["confidence"] < 0.70:
        return None
    return conf[0]


def check_control(view, t, frame=None, vision=None):
    if "index" in t:
        squares = sorted(
            (q for q in view["controls"] if q["kind"] == "square"),
            key=lambda q: (round(q["center"][1] / 6), q["center"][0]),
        )
        return squares[t["index"] - 1] if len(squares) >= t["index"] else None
    pairs = checkbox_words(view)
    word = match([w for w, _ in pairs], t["label"])
    hits = [c for w, c in pairs if w is word]
    if len(hits) == 1:
        return hits[0]
    if frame is None or vision is None:
        return None
    # Re-recognize *all* detected neighboring label crops without hinting the
    # OCR model with any desired string. Only a unique exact recognition binds.
    candidates = []
    for w, c in pairs:
        x0, y0, x1, y1 = w["box"]
        r = vision.recognize_crop(frame, [x0 - 2, y0 - 2, x1 + 2, y1 + 2])
        if r and r[1] >= 0.80 and folded(r[0]) == folded(t["label"]):
            candidates.append(c)
    return candidates[0] if len(candidates) == 1 else None


def button(view, t):
    w = match(view["words"], t["text"])
    if w is None:
        return None
    choices = [
        c
        for c in view["controls"]
        if c["kind"] == "button"
        and inside(w["center"], c["box"])
        and c["insideText"] == [w["text"]]
    ]
    # Nested duplicate border/text contours are same visible button if the
    # intended word belongs to all; click within that word, not outer border.
    if not choices:
        return None
    return w["center"]


def field(view):
    inputs = [q for q in view["controls"] if q["kind"] == "input"]
    return inputs[0] if len(inputs) == 1 else None


def bound_field(view, original):
    # Focus/typing can split the inner edit contour into two pieces. Use the
    # unique full border with strong overlap, not 'exactly one input contour'.
    candidates = [
        c for c in view["controls"] if c["kind"] == "input" and same_field(original, c)
    ]
    return candidates[0] if len(candidates) == 1 else None


def visible_field_text(view, c):
    return [w for w in view["words"] if inside(w["center"], c["box"], 1)]


def same_field(a, b):
    if not a or not b:
        return False
    ix = max(0, min(a["box"][2], b["box"][2]) - max(a["box"][0], b["box"][0]))
    iy = max(0, min(a["box"][3], b["box"][3]) - max(a["box"][1], b["box"][1]))
    areas = [(q["box"][2] - q["box"][0]) * (q["box"][3] - q["box"][1]) for q in (a, b)]
    return (
        max(abs(x - y) for x, y in zip(a["center"], b["center"])) < 4
        and ix * iy / (sum(areas) - ix * iy) > 0.65
    )


def empty_pixels(f, c):
    x0, y0, x1, y1 = [int(round(x)) for x in c["box"]]
    patch = f.rgb[y0 + 3 : y1 - 3, x0 + 3 : x1 - 3]
    return patch.size > 0 and float((patch.min(axis=2) < 150).mean()) < 0.015


class FastExecutor:
    def __init__(self, task, vision, proposal, lease=None, after_snapshot=None):
        self.task = task
        self.vision = vision
        self.proposal = proposal
        self.lease = lease or Lease(
            task.observe().utterance, proposal, task.start + task.timer_ms / 1000
        )
        self.guard = Guard(task, self.lease)
        self.guard.on_fresh = (
            (lambda f: after_snapshot(f, None, self.lease)) if after_snapshot else None
        )
        self.history = []
        self.views = []
        self.after_snapshot = after_snapshot

    def see(self, force_full=False):
        f = self.task.observe()
        v = self.vision.observe(f, force_full)
        self.views.append(
            {"atMs": (time.perf_counter() - self.task.start) * 1000, "view": v}
        )
        if self.after_snapshot:
            self.after_snapshot(f, v, self.lease)
        return f, v

    def selection_ok(self, f, v, final=False):
        targets = []
        for t in self.proposal.tickets:
            if t["op"] != "check":
                continue
            c = check_control(v, t, f, self.vision)
            if c is None:
                return False
            if c["center"] in targets:
                return False
            targets.append(c["center"])
            if final and not c["checked"]:
                return False
        if self.proposal.exact_selection:
            # No non-target box may already be selected, or later become selected.
            if any(
                c["checked"] and c["center"] not in targets
                for c in v["controls"]
                if c["kind"] == "square"
            ):
                return False
        return True

    def preflight(self, f, v):
        if not self.selection_ok(f, v):
            return False
        for t in self.proposal.tickets:
            if t["op"] == "click" and button(v, t) is None:
                return False
            if t["op"] == "fill" and field(v) is None:
                return False
            if t["op"] == "slider" and Executor.slider(v) is None:
                return False
        return True

    def check(self, t):
        for _ in range(2):
            f, v = self.see()
            c = check_control(v, t, f, self.vision)
            if c is None:
                return False, "checkbox target ambiguous/missing"
            if c["checked"]:
                return True, "already visually checked"
            if not self.guard.send(t, f, "click", c["center"], target=c["center"]):
                if not self.lease.live():
                    break
                continue
            if self.task.finished:
                return False, "terminal after reversible check"
            f, v = self.see()
            p = check_control(v, t, f, self.vision)
            return (
                bool(p and p["checked"]),
                "checked state verified"
                if p and p["checked"]
                else "check postcondition absent",
            )
        return False, "lease/pixel hold"

    def fill(self, t):
        f, v = self.see()
        c = field(v)
        if c is None or visible_field_text(v, c) or not empty_pixels(f, c):
            return False, "field not uniquely visible and empty"
        if (
            not self.guard.send(t, f, "click", c["center"], target=c["center"])
            or self.task.finished
        ):
            return False, "field focus not admitted"
        focused, w = self.see()
        d = field(w)
        if not same_field(c, d) or visible_field_text(w, d):
            return False, "field anchor not sustained after click"
        # A visible focus/caret/border mutation and unchanged field identity
        # is required before typing; no keyboard action into arbitrary focus.
        x0, y0, x1, y1 = [int(round(q)) for q in d["box"]]
        if np.array_equal(focused.rgb[y0:y1, x0:x1], f.rgb[y0:y1, x0:x1]):
            return False, "focus not visually evidenced"
        for _ in range(2):
            if self.guard.send(t, focused, "type", t["text"]):
                if self.task.finished:
                    return False, "unexpected terminal after typing"
                # Let a blinking caret clear naturally if OCR cannot read
                # the current text. No more ordinary input before exact proof.
                for attempt in range(3):
                    fr, r = self.see()
                    dd = bound_field(r, c)
                    candidates = visible_field_text(r, dd) if dd else []
                    hit = next(
                        (
                            q
                            for q in candidates
                            if q["text"] == t["text"] and q["confidence"] >= 0.7
                        ),
                        None,
                    )
                    if not hit and dd:
                        for q in candidates:
                            x0, y0, x1, y1 = q["box"]
                            # Recognition-only on the independently detected text
                            # crop, clipped to the matching edit control's interior.
                            box = [
                                max(dd["box"][0] + 2, x0 - 1),
                                max(dd["box"][1] + 2, y0 - 1),
                                min(dd["box"][2] - 2, x1 + 1),
                                min(dd["box"][3] - 2, y1 + 1),
                            ]
                            rr = self.vision.recognize_crop(fr, box)
                            if rr and rr[0] == t["text"] and rr[1] >= 0.80:
                                hit = True
                                break
                    if hit:
                        return True, "exact typed literal visible"
                    if self.task.finished or not self.lease.live():
                        break
                    time.sleep(0.18)
                    self.task.step("none")
                return False, "typed literal OCR postcondition absent"
            if not self.lease.live():
                break
            # Retry only on same unique visibly unchanged empty field, no
            # intervening ordinary input and no changed utterance/lease.
            focused, w = self.see()
            d = field(w)
            if (
                not same_field(c, d)
                or visible_field_text(w, d)
                or np.array_equal(focused.rgb[y0:y1, x0:x1], f.rgb[y0:y1, x0:x1])
            ):
                break
        return False, "field typing held by freshness"

    def slider_observation(self):
        f, v = self.see()
        # Geometry supplies the unique handle/track, independently of text.
        candidates = [
            q for q in v["controls"] if q["kind"] == "slider" and "handle" in q
        ]
        if len(candidates) != 1:
            f, v = self.see(force_full=True)
            candidates = [
                q for q in v["controls"] if q["kind"] == "slider" and "handle" in q
            ]
        if len(candidates) != 1:
            return f, v, None
        c = candidates[0].copy()
        x = c["box"][2]
        y = c["center"][1]
        # Two independent crops of the *visible adjacent numeric label* agree.
        # No inferred range, fuzzy sign correction or target-fed recognition.
        r1 = self.vision.recognize_crop(f, [x + 1, y - 8, x + 26, y + 9])
        r2 = self.vision.recognize_crop(f, [x + 2, y - 6, x + 20, y + 7])
        if (
            r1
            and r2
            and r1[0] == r2[0]
            and min(r1[1], r2[1]) >= 0.85
            and re.fullmatch(r"-?\d{1,3}", r1[0])
        ):
            c["visibleValue"] = int(r1[0])
            return f, v, c
        # Otherwise use a full re-read but refuse a missing/low-confidence number.
        f, v = self.see(force_full=True)
        s = Executor.slider(v)
        if s is None:
            return f, v, None
        nums = [
            w
            for w in v["words"]
            if str(s["visibleValue"]) == w["text"]
            and w["confidence"] >= 0.85
            and s["box"][2] - 2 <= w["center"][0] <= s["box"][2] + 35
            and abs(w["center"][1] - s["center"][1]) <= 11
        ]
        return f, v, s if len(nums) == 1 else None

    def slider(self, t):
        f, v, c = self.slider_observation()
        want = t["value"]
        if c is None:
            return False, "slider unreadable"
        if c["visibleValue"] == want:
            return True, "already at goal"
        if (
            not self.guard.send(t, f, "click", c["handle"], target=c["handle"])
            or self.task.finished
        ):
            return False, "slider focus not admitted"
        estimated = False
        for _ in range(17):
            f, v, cur = self.slider_observation()
            if cur is None:
                return False, "slider value/handle absent"
            value = cur["visibleValue"]
            if value == want:
                return True, "numerical postcondition verified"
            key = "<ArrowRight>" if want > value else "<ArrowLeft>"
            if not self.guard.send(t, f, "key", key):
                if self.lease.live():
                    continue
                return False, "slider held"
            if self.task.finished:
                return False, "unexpected terminal after slider"
            fr, after, a = self.slider_observation()
            if a is None or abs(want - a["visibleValue"]) >= abs(want - value):
                return False, "slider not visibly progressing"
            if a["visibleValue"] == want:
                return True, "numerical postcondition verified"
            # Calibrate one observed movement from current pixels. A bounded,
            # reversible track click may avoid repeated arrows. No hidden range
            # or answer; the change must be verified before further movement.
            dv = a["visibleValue"] - value
            dx = a["handle"][0] - cur["handle"][0]
            if (
                not estimated
                and dv
                and abs(want - a["visibleValue"]) >= 3
                and abs(dx) > 0.5
                and dx / dv > 0
            ):
                estimated = True
                px = a["handle"][0] + (want - a["visibleValue"]) * dx / dv
                px = float(np.clip(px, a["box"][0] + 4, a["box"][2] - 4))
                point = [float(px), a["handle"][1]]
                if inside(point, a["box"]) and a["box"][0] + 3 <= px <= a["box"][2] - 3:
                    if self.guard.send(t, fr, "click", point, target=point):
                        if self.task.finished:
                            return False, "unexpected terminal on calibrated track"
                        _, _, b = self.slider_observation()
                        if b is None or abs(want - b["visibleValue"]) >= abs(
                            want - a["visibleValue"]
                        ):
                            return False, "calibrated adjustment did not progress"
                        if b["visibleValue"] == want:
                            return True, "calibrated value visually verified"
        return False, "slider step budget"

    def click(self, t):
        for _ in range(2):
            f, v = self.see()
            if not self.selection_ok(f, v, final=True):
                return False, "selection incomplete/extra"
            p = button(v, t)
            if p is None:
                return False, "button not uniquely visible"
            if self.guard.send(t, f, "click", p, target=p):
                return True, "authorized visible click"
            if not self.lease.live():
                break
        return False, "button lease/pixel hold"

    def run(self):
        f, v = self.see()
        if not self.preflight(f, v):
            self.lease.revoke("unresolved initial control")
            return "preflight hold"
        for t in self.proposal.tickets:
            if not self.lease.live() or self.task.finished:
                break
            t0 = time.perf_counter()
            ok, note = {
                "check": self.check,
                "fill": self.fill,
                "slider": self.slider,
                "click": self.click,
            }[t["op"]](t)
            self.history.append(
                {
                    "ticket": t,
                    "ok": bool(ok),
                    "note": note,
                    "ms": (time.perf_counter() - t0) * 1000,
                }
            )
            if not ok:
                self.lease.revoke(note)
                return note
            self.lease.advance()
        return "terminal" if self.task.finished else "contract exhausted or held"
