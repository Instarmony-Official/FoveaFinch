"""Only the displayed RGB frame. No import from the world's private state."""

from gallery.vision import read

PATTERNS = ("plain", "striped", "dotted")
HEADER = 58


def see(frame):
    # The visible warning panel has three pictograms, highlighted by a red border.
    banned = []
    for i, p in enumerate(PATTERNS):
        x = 16 + 74 * i
        pixels = [frame.getpixel((x + k, 9)) for k in (11, 20, 29, 38, 47)]
        if sum(r > 180 and g < 130 and b < 130 for r, g, b in pixels) >= 3:
            banned.append(p)
    a, items = read(frame.crop((0, HEADER, frame.width, frame.height)))
    for i in items:
        i["y"] += HEADER
    return dict(
        anchor=a,
        items=items,
        ban=banned[0] if len(banned) == 1 else None,
        safe=len(banned) <= 1,
    )


def signature(v):
    return (
        tuple(sorted((x["shape"], x["pattern"]) for x in v["items"])),
        v["ban"],
        v["safe"],
    )
