"""Verify public recorded RGB/PNG evidence without running a browser or model."""

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image
import numpy as np

from .pixels import Anchors, canvas, digest, equal
from .score import score

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs/editor"


def raster(p):
    with Image.open(p) as im:
        return np.array(im.convert("RGB"))


def verify(study):
    raw = json.loads((DOC / (study + "-raw.json")).read_text(encoding="utf8"))
    scored = json.loads((DOC / (study + "-scored.json")).read_text(encoding="utf8"))
    assert score(raw) == scored, "published score differs from raw records"
    anchors = Anchors()
    checked = exact_count = macros = unverified_errors = unrun = 0
    for row in raw["rows"]:
        if row["status"] == "not_run":
            unrun += 1
            continue
        if row["status"] == "attempted_error":
            unverified_errors += 1
            continue
        q = DOC / (study + "-evidence") / (row["id"] + "-" + row["mode"])
        ref = raster(ROOT / "editor_lab/tasks" / row["id"] / "reference.png")
        first = canvas(raster(q / "initial-screen.png"), anchors)
        assert digest(first) == row["initialRgbSha"], q
        assert digest(ref) == (row.get("targetRgbSha") or row["referenceRgbSha"]), q
        final = raster(q / "final-visible-canvas.png")
        assert equal(final, ref) == row["visibleMatched"], q
        actual = q / "actual-output.png"
        exact = False
        if actual.exists():
            assert row.get("download"), q
            assert (
                hashlib.sha256(actual.read_bytes()).hexdigest()
                == row["download"]["fileSha"]
            ), q
            with Image.open(actual) as im:
                exact = im.format == "PNG" and equal(np.array(im.convert("RGB")), ref)
        assert exact == row["success"], q
        for i, macro in enumerate(row["macroHistory"], 1):
            # The saved screenshot comes from the real editor after the macro.
            if macro["ok"]:
                post = canvas(raster(q / f"macro-{i:02d}.png"), anchors)
                assert digest(post) == macro["actualSha"] == macro["expectedSha"], (
                    q,
                    i,
                )
                macros += 1
        checked += 1
        exact_count += exact
    print(
        study,
        "validated",
        checked,
        "actual trial rows,",
        exact_count,
        "exact actual exports,",
        macros,
        "actual screenshot macro postconditions;",
        unrun,
        "unrun,",
        unverified_errors,
        "attempt errors retained",
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "study", choices=["diagnostic", "model"], default="diagnostic", nargs="?"
    )
    verify(ap.parse_args().study)
