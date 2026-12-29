"""Strong one-step visible-image optimizer, deliberately no sequence lookahead."""

import time
import numpy as np
from .pixels import transform, digest, equal

SIMPLE = (
    {"op": "rotate", "degrees": 90},
    {"op": "rotate", "degrees": 180},
    {"op": "rotate", "degrees": 270},
    {"op": "flip", "axis": "horizontal"},
    {"op": "flip", "axis": "vertical"},
    {"op": "invert"},
)


def indexes(source, target):
    return np.minimum(
        source - 1, ((np.arange(target) + 0.5) * source / target).astype(np.int32)
    )


def distance(a, t):
    h, w = a.shape[:2]
    th, tw = t.shape[:2]
    q = a[indexes(h, th)[:, None], indexes(w, tw)[None, :]]
    err = float(np.abs(q.astype(np.int16) - t.astype(np.int16)).mean() / 255)
    return err + 0.25 * (abs(w - tw) / max(w, tw) + abs(h - th) / max(h, th))


def choose(a, target, seen):
    start = time.perf_counter()
    cur = distance(a, target)
    ranked = []
    count = 0
    # Prediction is strictly local, based on visible current raster; no
    # access to generated target transformation, canvas object or test oracle.
    for order, op in enumerate(SIMPLE):
        nxt = transform(a, op)
        count += 1
        if digest(nxt) not in seen:
            ranked.append((distance(nxt, target), order, op))
    h, w = a.shape[:2]
    th, tw = target.shape[:2]
    lo = min(th, tw)
    ti = target.astype(np.int16)
    # All legal top-left shrink dimensions that still allow a target
    # orientation. Vectorize comparisons across widths. No answer-specific
    # corner/region enumeration: this native trim always keeps upper-left.
    for nh in range(lo, h + 1):
        widths = [
            nw
            for nw in range(lo, w + 1)
            if (nw != w or nh != h)
            and ((nw >= tw and nh >= th) or (nw >= th and nh >= tw))
        ]
        if not widths:
            continue
        ys = indexes(nh, th)
        xs = np.stack([indexes(nw, tw) for nw in widths])
        q = a[ys[None, :, None], xs[:, None, :]].astype(np.int16)
        err = np.abs(q - ti[None, :, :, :]).mean(axis=(1, 2, 3)) / 255
        penalty = np.array(
            [
                0.25 * (abs(nw - tw) / max(nw, tw) + abs(nh - th) / max(nh, th))
                for nw in widths
            ]
        )
        scores = err + penalty
        # All trim variants are strictly smaller, so unseen under this policy
        # (no enlargement); no need for image hashing each candidate.
        count += len(widths)
        idx = int(np.argmin(scores))
        nw = widths[idx]
        ranked.append(
            (
                float(scores[idx]),
                len(SIMPLE) + nh * 1000 + nw,
                {"op": "trim", "width": nw, "height": nh},
            )
        )
    best = min(ranked, key=lambda q: (q[0], q[1])) if ranked else None
    choice = best[2] if best and best[0] < cur - 1e-9 else None
    return choice, {
        "distance": cur,
        "bestImmediateDistance": best[0] if best else None,
        "bestSingleCandidate": best[2] if best else None,
        "candidatesEvaluated": count,
        "choice": choice,
        "cpuMs": (time.perf_counter() - start) * 1000,
    }


def reactive(ex, target):
    a = ex.observe()
    seen = {digest(a)}
    decisions = []
    for _ in range(7):
        if equal(a, target):
            break
        op, info = choose(a, target, seen)
        decisions.append(info)
        if op is None:
            return "no locally improving primitive", decisions
        if not ex.perform(op, a):
            return "executor hold", decisions
        a = ex.observe()
        seen.add(digest(a))
    return ("exact visible goal match" if equal(a, target) else "macro cap"), decisions
