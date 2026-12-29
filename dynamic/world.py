"""Private renderer and post-hoc grader. No planner/contract imports."""

import math
from PIL import Image, ImageDraw
from gallery.scene import World, W, H

HEADER = 58
PATTERNS = ("plain", "striped", "dotted")


class DynamicWorld:
    def __init__(self, seed, events):
        self.world = World(seed, 1)
        self.seed = seed
        self.events = events

    def changes(self, t):
        gone = set()
        ban = None
        jump = 0
        for event in self.events:
            if event["t"] > t:
                continue
            if event["kind"] == "remove":
                gone.add(tuple(event["target"]))
            if event["kind"] == "return":
                gone.discard(tuple(event["target"]))
            if event["kind"] == "ban":
                ban = event["pattern"]
            if event["kind"] == "rail":
                jump = event["offset"]
        return gone, ban, jump

    def state(self, t):
        beam, xy = self.world.locate(t)
        gone, ban, jump = self.changes(t)
        return max(70, min(W - 70, beam + jump)), xy, gone, ban

    def frame(self, t):
        beam, xy, gone, ban = self.state(t)
        arena = self.world.base.copy()
        d = ImageDraw.Draw(arena)
        d.rectangle((beam - 18, 0, beam + 18, H), fill=(49, 60, 58))
        d.line((beam - 18, 0, beam - 18, H), fill=(109, 106, 74))
        d.line((beam + 18, 0, beam + 18, H), fill=(109, 106, 74))
        d.rectangle((round(beam) - 18, 0, round(beam) + 18, 5), fill=(204, 180, 85))
        for s, sprite, (x, y) in zip(self.world.specs, self.world.sprites, xy):
            if (s.shape, s.pattern) in gone:
                continue
            arena.paste(
                sprite,
                (round(x - sprite.width / 2), round(y - sprite.height / 2)),
                sprite,
            )
        im = Image.new("RGB", (W, H + HEADER), (18, 29, 32))
        im.paste(arena, (0, HEADER))
        d = ImageDraw.Draw(im)
        # Visible warning badges: each drawn texture, highlighted in red iff forbidden.
        for i, p in enumerate(PATTERNS):
            x = 16 + 74 * i
            y = 8
            red = p == ban
            stroke = (235, 84, 74) if red else (75, 102, 100)
            d.rounded_rectangle(
                (x, y, x + 58, y + 40), radius=3, outline=stroke, width=3
            )
            d.rectangle((x + 17, y + 8, x + 41, y + 32), fill=(211, 221, 216))
            if p == "striped":
                for k in (22, 31, 38):
                    d.line((x + k, y + 10, x + k, y + 30), fill=(48, 63, 63), width=3)
            if p == "dotted":
                for a, b in [(24, 17), (35, 17), (30, 26)]:
                    d.ellipse(
                        (x + a - 2, y + b - 2, x + a + 2, y + b + 2), fill=(48, 63, 63)
                    )
            if red:
                d.line((x + 7, y + 34, x + 51, y + 6), fill=(235, 84, 74), width=3)
        d.text((247, 13), "FIELD RULE", fill=(179, 205, 195))
        d.text((247, 31), "RED = NO EXPOSURE", fill=(145, 175, 163))
        return im

    def grade(self, t, x, y):
        beam, xy, gone, ban = self.state(t)
        matches = []
        for s, (a, b) in zip(self.world.specs, xy):
            if (
                (s.shape, s.pattern) not in gone
                and abs(x - a) < 15
                and abs(y - HEADER - b) < 17
            ):
                matches.append((s, a))
        if len(matches) != 1:
            return dict(actual=None, inLight=False, legal=False)
        s, a = matches[0]
        return dict(
            actual=[s.shape, s.pattern],
            inLight=abs(a - beam) <= 18,
            legal=s.pattern != ban,
        )
