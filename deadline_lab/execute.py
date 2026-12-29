"""Common pixel-bound finite action resolver for both future direct/async modes."""

import time
import numpy as np
from miniwob_lab.executor import checkbox_words, folded, inside, Executor
from .guard import Guard, Lease


def match(words, target):
    # Reject any confusable duplicates. Do not use fuzzy edit-distance rescue.
    conf = [w for w in words if folded(w["text"]) == folded(target)]
    if len(conf) != 1 or conf[0]["confidence"] < 0.70:
        return None
    return conf[0]


def check_control(view, t):
    if "index" in t:
        squares = sorted(
            (q for q in view["controls"] if q["kind"] == "square"),
            key=lambda q: (round(q["center"][1] / 6), q["center"][0]),
        )
        return squares[t["index"] - 1] if len(squares) >= t["index"] else None
    pairs = checkbox_words(view)
    word = match([w for w, _ in pairs], t["label"])
    hits = [c for w, c in pairs if w is word]
    return hits[0] if len(hits) == 1 else None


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


def visible_field_text(view, c):
    return [w for w in view["words"] if inside(w["center"], c["box"], 1)]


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
        self.history = []
        self.views = []
        self.after_snapshot = after_snapshot

    def see(self):
        f = self.task.observe()
        v = self.vision.observe(f)
        self.views.append(
            {"atMs": (time.perf_counter() - self.task.start) * 1000, "view": v}
        )
        if self.after_snapshot:
            self.after_snapshot(f, v, self.lease)
        return f, v

    def selection_ok(self, v, final=False):
        targets = []
        for t in self.proposal.tickets:
            if t["op"] != "check":
                continue
            c = check_control(v, t)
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

    def preflight(self, v):
        if not self.selection_ok(v):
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
            c = check_control(v, t)
            if c is None:
                return False, "checkbox target ambiguous/missing"
            if c["checked"]:
                return True, "already visually checked"
            if not self.guard.send(t, f, "click", c["center"]):
                if not self.lease.live():
                    break
                continue
            if self.task.finished:
                return False, "terminal after reversible check"
            _, v = self.see()
            p = check_control(v, t)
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
        if not self.guard.send(t, f, "click", c["center"]) or self.task.finished:
            return False, "field focus not admitted"
        focused, w = self.see()
        d = field(w)
        if (
            d is None
            or max(abs(a - b) for a, b in zip(c["box"], d["box"])) > 4
            or visible_field_text(w, d)
        ):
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
                _, r = self.see()
                dd = field(r)
                candidates = visible_field_text(r, dd) if dd else []
                hit = next(
                    (
                        q
                        for q in candidates
                        if q["text"] == t["text"] and q["confidence"] >= 0.7
                    ),
                    None,
                )
                return (
                    bool(hit),
                    "exact typed literal visible"
                    if hit
                    else "typed literal OCR postcondition absent",
                )
            if not self.lease.live():
                break
            # Retry only on same unique visibly unchanged empty field, no
            # intervening ordinary input and no changed utterance/lease.
            focused, w = self.see()
            d = field(w)
            if (
                d is None
                or max(abs(a - b) for a, b in zip(c["box"], d["box"])) > 4
                or visible_field_text(w, d)
            ):
                break
        return False, "field typing held by freshness"

    def slider(self, t):
        f, v = self.see()
        c = Executor.slider(v)
        want = t["value"]
        if c is None:
            return False, "slider unreadable"
        if c["visibleValue"] == want:
            return True, "already at goal"
        if not self.guard.send(t, f, "click", c["handle"]) or self.task.finished:
            return False, "slider focus not admitted"
        # Every key individually has an observed current value and a fresh
        # full-screen equality/lease check. A model cannot inject a series.
        for _ in range(20):
            f, v = self.see()
            cur = Executor.slider(v)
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
            _, after = self.see()
            a = Executor.slider(after)
            if a is None or abs(want - a["visibleValue"]) >= abs(want - value):
                return False, "slider not visibly progressing"
        return False, "slider step budget"

    def click(self, t):
        for _ in range(2):
            f, v = self.see()
            if not self.selection_ok(v, final=True):
                return False, "selection incomplete/extra"
            p = button(v, t)
            if p is None:
                return False, "button not uniquely visible"
            if self.guard.send(t, f, "click", p):
                return True, "authorized visible click"
            if not self.lease.live():
                break
        return False, "button lease/pixel hold"

    def run(self):
        f, v = self.see()
        if not self.preflight(v):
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
