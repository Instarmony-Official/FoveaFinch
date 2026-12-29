"""Development-only visual sampling via generic, visible-room exploration."""

from pathlib import Path
from PIL import Image, ImageDraw
import json
from .env import LocalEpisode, TILE
from .vision import shape_features, classify, walkable
from .memory import Memory

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "proof/babyai-calibration"


def main():
    samples = {}
    rows = []
    for seed in (101, 202, 303, 404):
        with LocalEpisode(seed, limit=80) as e:
            mem = Memory()
            for i in range(80):
                f = e.observe()
                mem.update(f)
                for r in range(7):
                    for c in range(7):
                        if (r, c) == (6, 3):
                            continue
                        tile = f.rgb[
                            r * TILE : (r + 1) * TILE, c * TILE : (c + 1) * TILE
                        ]
                        typ, feat = shape_features(tile)
                        if feat:
                            sig = feat["sig"] + "-" + feat["color"]
                            if sig not in samples:
                                samples[sig] = (
                                    tile.copy(),
                                    {
                                        k: v
                                        for k, v in feat.items()
                                        if k not in {"mask", "bbox"}
                                    },
                                    classify(tile).__dict__,
                                )
                if e.ended or mem.conflicts:
                    break
                paths = mem.paths()
                # Traverse unknown doors as visible local controls first;
                # then scan other reachable views. No objective or reward query.
                doors = [
                    (len(path), p, path)
                    for p, t in mem.tiles.items()
                    if t.kind == "door"
                    and t.state == "closed"
                    and (path := mem.face(p, paths)) is not None
                ]
                if doors:
                    _, p, path = min(doors, key=lambda q: (q[0], q[1]))
                    action = path[0] if path else "toggle"
                else:
                    frontier = [
                        (len(path), state, path)
                        for state, path in paths.items()
                        if state not in mem.views and path
                    ]
                    if not frontier:
                        break
                    action = min(frontier, key=lambda q: (q[0], q[1]))[2][0]
                if action == "forward" and not walkable(mem.front):
                    break
                if action == "toggle" and not (
                    mem.front.kind == "door" and mem.front.state == "closed"
                ):
                    break
                mem.after_action(action)
                e.step(action)
            row = {
                "seed": seed,
                "steps": len(e.trace),
                "conflicts": mem.conflicts,
                "visibleTiles": len(mem.tiles),
                "trace": e.result(),
            }
            rows.append(row)
            print(seed, row["steps"], row["conflicts"][:2], len(samples), flush=True)
    OUT.mkdir(exist_ok=True)
    names = list(samples)
    width = 700
    cols = 7
    cellw = 100
    cellh = 109
    im = Image.new(
        "RGB", (width, cellh * ((len(names) + cols - 1) // cols)), (235, 235, 235)
    )
    d = ImageDraw.Draw(im)
    visible = []
    for i, name in enumerate(names):
        tile, feat, guess = samples[name]
        x = (i % cols) * cellw
        y = (i // cols) * cellh
        im.paste(
            Image.fromarray(tile).resize((64, 64), Image.Resampling.NEAREST),
            (x + 18, y),
        )
        label = f"{i} {guess['kind']}"
        d.text((x + 3, y + 66), label, fill=(10, 10, 10))
        d.text(
            (x + 3, y + 82),
            f"{feat['color']} {feat['w']}x{feat['h']} {feat['density']:.2f}",
            fill=(10, 10, 10),
        )
        Image.fromarray(tile).save(OUT / f"sprite-{i:03}.png")
        visible.append(
            {"index": i, "signature": name, "features": feat, "guess": guess}
        )
    im.save(OUT / "sprite-sheet.png")
    (OUT / "scan.json").write_text(
        json.dumps({"rows": rows, "sprites": visible}, indent=2), encoding="utf8"
    )


if __name__ == "__main__":
    main()
