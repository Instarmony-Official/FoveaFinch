"""Visible classic JS Paint RGB geometry and generic visual anchors."""

import json, hashlib
from pathlib import Path
from PIL import Image
import numpy as np

HERE = Path(__file__).resolve().parent
ANCHOR_DIR = HERE / "anchors"
ORIGIN = (61, 25)
WORKSPACE = np.array([128, 128, 128], dtype=np.uint8)


class Anchors:
    def __init__(self):
        self.boxes = json.loads((ANCHOR_DIR / "anchors.json").read_text())
        self.images = {
            name: np.array(Image.open(ANCHOR_DIR / (name + ".png")).convert("RGB"))
            for name in self.boxes
        }

    def matches(self, rgb, name, ratio=0.94):
        x0, y0, x1, y1 = self.boxes[name]
        p = rgb[y0:y1, x0:x1]
        ref = self.images[name]
        return (
            p.shape == ref.shape
            and float(
                (
                    np.abs(p.astype(np.int16) - ref.astype(np.int16)).max(axis=2) <= 2
                ).mean()
            )
            >= ratio
        )

    def assert_anchor(self, rgb, name, ratio=0.94):
        if not self.matches(rgb, name, ratio):
            raise RuntimeError("visible anchor missing: " + name)


def canvas(rgb, anchors):
    # Specific transparent adapter for this real classic English UI at 100%.
    # Deliberately reject assets whose workspace-colored pixels could make
    # the visible bounds ambiguous. No reading actual canvas object.
    if rgb.shape != (768, 1024, 3):
        raise RuntimeError("wrong viewport")
    anchors.assert_anchor(rgb, "classic-image", 0.86)
    if not np.all(rgb[400:405, 800:805] == WORKSPACE):
        raise RuntimeError("classic workspace not visible")
    x, y = ORIGIN
    row = np.all(rgb[y, x : x + 180] == WORKSPACE, axis=1)
    col = np.all(rgb[y : y + 180, x] == WORKSPACE, axis=1)
    w = int(np.argmax(row)) if row.any() else 0
    h = int(np.argmax(col)) if col.any() else 0
    if not 1 <= w <= 160 or not 1 <= h <= 160:
        raise RuntimeError("canvas bounds not confidently visible")
    p = rgb[y : y + h, x : x + w].copy()
    if np.any(np.all(p == WORKSPACE, axis=2)):
        raise RuntimeError("ambiguous workspace-gray pixels in canvas")

    def edge_ok(strip):
        gray = np.all(strip == WORKSPACE, axis=2)
        handle = np.all(strip == np.array([0, 0, 128]), axis=2)
        return bool(np.all(gray | handle) and handle.sum() <= 9)

    if not edge_ok(rgb[y + 3 : y + h - 3, x + w : x + w + 2]) or not edge_ok(
        rgb[y + h : y + h + 2, x + 3 : x + w - 3]
    ):
        raise RuntimeError("canvas perimeter not visible")
    return p


def digest(arr):
    return hashlib.sha256(np.ascontiguousarray(arr).tobytes()).hexdigest()


def op_valid(o, a):
    if not isinstance(o, dict):
        return False
    op = o.get("op")
    if op == "rotate":
        return (
            set(o) == {"op", "degrees"}
            and type(o["degrees"]) == int
            and o["degrees"] in (90, 180, 270)
        )
    if op == "flip":
        return set(o) == {"op", "axis"} and o["axis"] in ("horizontal", "vertical")
    if op == "invert":
        return set(o) == {"op"}
    if op == "trim":
        return (
            set(o) == {"op", "width", "height"}
            and all(type(o[k]) == int for k in ("width", "height"))
            and 1 <= o["width"] <= a.shape[1]
            and 1 <= o["height"] <= a.shape[0]
            and (o["width"], o["height"]) != (a.shape[1], a.shape[0])
        )
    return False


def transform(a, o):
    if not op_valid(o, a):
        raise ValueError("typed action outside visible canvas")
    if o["op"] == "rotate":
        return np.rot90(a, -o["degrees"] // 90).copy()
    if o["op"] == "flip":
        return np.flip(a, axis=1 if o["axis"] == "horizontal" else 0).copy()
    if o["op"] == "invert":
        return 255 - a
    return a[: o["height"], : o["width"]].copy()


def equal(a, b):
    return a.shape == b.shape and np.array_equal(a, b)
