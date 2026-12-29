"""Private synthetic environment. Its RNG and scoring are not accessible to perception or planners."""

from dataclasses import dataclass
from itertools import product
import math
import random
from PIL import Image, ImageDraw

W, H = 560, 460
SHAPES = ("circle", "triangle", "square")
PATTERNS = ("plain", "striped", "dotted")
COLORS = ("paper",)


@dataclass(frozen=True)
class Specimen:
    shape: str
    pattern: str
    lane: int
    size: int
    phase: float
    speed: float
    tilt: float
    brightness: int


def glyph(s: Specimen):
    # Sprite is rendered from shape and texture geometry; percept never sees this object.
    im = Image.new("RGBA", (72, 72))
    mask = Image.new("L", im.size)
    d = ImageDraw.Draw(mask)
    bound = (12, 12, 60, 60)
    if s.shape == "square":
        d.rounded_rectangle(bound, radius=2, fill=255)
    elif s.shape == "circle":
        d.ellipse(bound, fill=255)
    else:
        d.polygon([(36, 10), (61, 61), (10, 61)], fill=255)
    ink = Image.new("RGBA", im.size, (s.brightness, s.brightness, s.brightness, 255))
    g = ImageDraw.Draw(ink)
    tex = (56, 61, 67, 255)
    if s.pattern == "dotted":
        # Keep all dots inside every silhouette.
        for x, y in [(30, 39), (42, 39), (36, 50)]:
            g.ellipse((x - 3, y - 3, x + 3, y + 3), fill=tex)
    if s.pattern == "striped":
        for x in (30, 40):
            g.rounded_rectangle((x - 2, 35, x + 2, 53), radius=1, fill=tex)
    im.paste(ink, (0, 0), mask)
    return im.resize((s.size, s.size), Image.Resampling.BICUBIC).rotate(
        s.tilt, Image.Resampling.BICUBIC, expand=True
    )


class World:
    def __init__(self, seed, variant):
        self.seed = seed
        self.variant = variant
        r = random.Random(seed)
        attrs = list(product(SHAPES, PATTERNS))
        r.shuffle(attrs)
        self.specs = [
            Specimen(
                a,
                b,
                i,
                r.randrange(49, 58) if variant else r.randrange(52, 57),
                r.random() * 920,
                r.uniform(82, 155),
                r.uniform(-11, 11) if variant else 0,
                r.randrange(212, 250),
            )
            for i, (a, b) in enumerate(attrs)
        ]
        self.sprites = [glyph(o) for o in self.specs]
        self.base = Image.new("RGB", (W, H), (23, 35, 42))
        d = ImageDraw.Draw(self.base)
        for y in range(18, H):
            v = 24 + int(14 * y / H)
            d.line((0, y, W, y), fill=(v, v + 9, v + 14))
        for i in range(9):
            d.line((0, 33 + i * 47 + 23, W, 33 + i * 47 + 23), fill=(47, 60, 62))
        for _ in range(35):
            x = r.randrange(W)
            y = r.randrange(18, H)
            d.point((x, y), fill=(88, 95, 96))

    def locate(self, t):
        beam = W / 2 + 55 * math.sin(t * 0.62 + self.seed * 0.13)
        xy = []
        for i, s in enumerate(self.specs):
            raw = (s.phase + t * s.speed) % 920
            x = 50 + (raw if raw <= 460 else 920 - raw)
            y = 33 + i * 47 + 3 * math.sin(t * 1.8 + s.phase)
            xy.append((x, y))
        return beam, xy

    def frame(self, t):
        beam, xy = self.locate(t)
        im = self.base.copy()
        d = ImageDraw.Draw(im)
        d.rectangle((beam - 18, 0, beam + 18, H), fill=(49, 60, 58))
        d.line((beam - 18, 0, beam - 18, H), fill=(109, 106, 74))
        d.line((beam + 18, 0, beam + 18, H), fill=(109, 106, 74))
        d.rectangle((round(beam) - 18, 0, round(beam) + 18, 5), fill=(204, 180, 85))
        for sprite, (x, y) in zip(self.sprites, xy):
            im.paste(
                sprite,
                (round(x - sprite.width / 2), round(y - sprite.height / 2)),
                sprite,
            )
        return im

    def grade(self, t, x, y):
        # Only used after action emission. Does not return a planning observation.
        beam, xy = self.locate(t)
        hits = [i for i, (a, b) in enumerate(xy) if abs(a - x) < 15 and abs(b - y) < 17]
        if len(hits) != 1:
            return None, False
        i = hits[0]
        s = self.specs[i]
        return [s.shape, s.pattern], abs(xy[i][0] - beam) <= 18
