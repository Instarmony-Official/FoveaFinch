"""Pixel-only classification of observed egocentric rendered tiles.

These features describe visual sprites; no upstream object/state integer
codes, grid, agent state, renderer internals or expert trajectories are read.
An unrecognized appearance is explicitly unknown.
"""

from dataclasses import dataclass
import hashlib
import numpy as np
from .env import TILE


@dataclass(frozen=True)
class Tile:
    kind: str
    color: str = ""
    state: str = ""
    signature: str = ""
    confidence: float = 1.0


MOVABLE = {"ball", "key", "box"}
PASSABLE = {"floor"}


def walkable(tile):
    return tile is not None and (
        tile.kind in PASSABLE or (tile.kind == "door" and tile.state == "open")
    )


def shape_features(rgb):
    # Crop gridline, then distinguish the observed monotone floor backdrop.
    core = rgb[1:-1, 1:-1].astype(np.int16)
    gray = core.max(2) - core.min(2)
    if np.all(core <= 3):
        return "unseen", None
    if (np.abs(core - 76).max(2) < 4).mean() > 0.985:
        return "floor", None
    if (np.abs(core - 146).max(2) < 5).mean() > 0.985:
        return "wall", None
    mask = (core.max(2) > 100) & ((gray > 15) | (core.min(2) > 100))
    if mask.sum() < 12:
        return "unknown", None
    ys, xs = np.where(mask)
    pixels = core[mask]
    # The visible highlight adds the common gray background; RGB channel
    # dominance or a genuinely gray sprite is determined from actual pixels.
    hot = pixels[(pixels.max(1) >= max(120, int(pixels.max()) - 15))]
    if len(hot) < 3:
        hot = pixels
    mean = np.median(hot, axis=0)
    palette = {
        "red": (255, 76, 76),
        "green": (76, 255, 76),
        "blue": (76, 76, 255),
        "purple": (154, 103, 213),
        "yellow": (255, 255, 76),
        "grey": (146, 146, 146),
    }
    distances = sorted(
        (float(np.linalg.norm(mean - np.array(rgb))), name)
        for name, rgb in palette.items()
    )
    color = (
        distances[0][1]
        if distances[0][0] < 55 and distances[1][0] - distances[0][0] > 18
        else "unknown"
    )
    h = int(ys.max() - ys.min() + 1)
    w = int(xs.max() - xs.min() + 1)
    bbox = mask[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
    sig = hashlib.sha256(mask.tobytes()).hexdigest()[:16]
    f = {
        "mask": mask,
        "bbox": bbox,
        "bounds": [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
        "w": w,
        "h": h,
        "area": int(mask.sum()),
        "density": float(mask.sum() / (w * h)),
        "color": color,
        "sig": sig,
    }
    return "sprite", f


def classify(rgb):
    typ, f = shape_features(rgb)
    if f is None:
        return Tile(typ)
    w, h, den, col, sig = (
        f["w"],
        f["h"],
        f["density"],
        f["color"],
        f["sig"],
    )
    if col == "unknown":
        return Tile("unknown", signature=sig, confidence=0)
    # Full-height visible door outline / open edge. Door state is inferred
    # from its shape and checked after toggle, not from an encoded state.
    if h >= 27:
        if w <= 9:
            return Tile("door", col, "open", sig, 0.95)
        if w >= 26:
            return Tile("door", col, "closed" if den < 0.65 else "locked", sig, 0.9)
    # The actual rendered ball is round and solid. Box/key distinction is
    # completed with calibration sprites from separate development observations.
    if 15 <= w <= 24 and 15 <= h <= 24 and 0.70 <= den <= 0.87 and abs(w - h) <= 2:
        return Tile("ball", col, "", sig, 0.9)
    if 16 <= w <= 26 and 16 <= h <= 26 and abs(w - h) <= 3 and den < 0.66:
        return Tile("box", col, "", sig, 0.8)
    if 8 <= w <= 25 and 12 <= h <= 27 and 0.12 <= den <= 0.7:
        return Tile("key", col, "", sig, 0.8)
    return Tile("unknown", col, "", sig, 0)


def perceive(screen):
    a = screen.rgb
    if a.shape != (7 * TILE, 7 * TILE, 3):
        raise ValueError("wrong pixel view")
    return [
        [
            Tile("self")
            if (r, c) == (6, 3)
            else classify(a[r * TILE : (r + 1) * TILE, c * TILE : (c + 1) * TILE])
            for c in range(7)
        ]
        for r in range(7)
    ]
