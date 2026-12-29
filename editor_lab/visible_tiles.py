"""Compact exact orientation descriptors computed solely from visible raster.

The synthetic asset's visible 24px lattice is a narrow perception adapter.
Canonical tile identity/orientation/inversion is computed from pixels, never
from generator metadata or target action labels. The canonical RGB bank is
not fed to the planner; IDs preserve exact tile equality/pose across views.
"""

import hashlib
import numpy as np

TILE = 24


def orient(a, o):
    x = np.rot90(a, -(o % 4))
    return np.flip(x, axis=1) if o >= 4 else x


def apply(a, op):
    if op.startswith("R"):
        return np.rot90(a, -int(op[1:]) // 90)
    if op == "H":
        return np.flip(a, axis=1)
    if op == "V":
        return np.flip(a, axis=0)
    raise ValueError("op")


PROTOTYPE = np.arange(9, dtype=np.uint8).reshape(3, 3)
TRANSITIONS = {
    name: [
        next(
            i
            for i in range(8)
            if np.array_equal(orient(PROTOTYPE, i), apply(orient(PROTOTYPE, o), name))
        )
        for o in range(8)
    ]
    for name in ("R90", "R180", "R270", "H", "V")
}


def tiles(a):
    h, w = a.shape[:2]
    if h % TILE or w % TILE or a.ndim != 3 or a.shape[2] != 3:
        raise ValueError("visible raster not aligned to known 24px asset lattice")
    return [
        [a[y : y + TILE, x : x + TILE] for x in range(0, w, TILE)]
        for y in range(0, h, TILE)
    ]


def canon(a):
    variants = [
        np.ascontiguousarray(orient(a, o) if not i else 255 - orient(a, o))
        for i in range(2)
        for o in range(8)
    ]
    return min(variants, key=lambda q: q.tobytes())


class VisibleTiles:
    def __init__(self, current, target):
        base = {}
        for img in (current, target):
            for row in tiles(img):
                for tile in row:
                    a = canon(tile)
                    key = hashlib.sha256(a.tobytes()).hexdigest()
                    base[key] = a
        self.bank = {k: (f"{i + 1:02d}", base[k]) for i, k in enumerate(sorted(base))}

    def encode(self, a):
        result = []
        ambiguous = 0
        for row in tiles(a):
            out = []
            for tile in row:
                t = canon(tile)
                k = hashlib.sha256(t.tobytes()).hexdigest()
                ident, b = self.bank[k]
                states = [
                    (o, i)
                    for o in range(8)
                    for i in range(2)
                    if np.array_equal(
                        tile, orient(b, o) if not i else 255 - orient(b, o)
                    )
                ]
                if not states:
                    raise RuntimeError("canonical visual tile reconstruction")
                if len(states) > 1:
                    ambiguous += 1
                o, i = states[0]
                out.append(f"{ident}:{o}:{i}")
            result.append(out)
        return {
            "width": a.shape[1],
            "height": a.shape[0],
            "rows": result,
            "ambiguousSymmetricTiles": ambiguous,
        }

    def packet(self, a, target, remaining):
        return {
            "tileSizePx": TILE,
            "current": self.encode(a),
            "reference": self.encode(target),
            "orientationTransitions": TRANSITIONS,
            "remainingEditingActions": remaining,
        }
