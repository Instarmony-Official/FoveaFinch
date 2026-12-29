"""Re-check all archived actual sheet screenshots and final values without API calls."""

import hashlib
import json
from pathlib import Path
from PIL import Image
import numpy as np
from .score import score
from .vision import Reader, Vision, source_digest
from .trial import grade

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs/sheet"


def raster(p):
    with Image.open(p) as im:
        return np.array(im.convert("RGB"))


def verify():
    raw = json.loads((DOC / "formal-raw.json").read_text(encoding="utf8"))
    assert score(raw) == json.loads(
        (DOC / "formal-scored.json").read_text(encoding="utf8")
    )
    labels_path = DOC / "author/formal-labels.json"
    assert (
        hashlib.sha256(labels_path.read_bytes()).hexdigest()
        == raw["registration"]["labelSha256"]
    )
    labels = {j["id"]: j for j in json.loads(labels_path.read_text(encoding="utf8"))}
    r = Reader()
    r.ocr = Vision().ocr
    rows = macros = success = 0
    for row in raw["rows"]:
        if row["status"] != "attempted":
            continue
        q = DOC / "formal-evidence" / f"{row['id']}-{row['mode']}"
        a = raster(q / "initial-screen.png")
        s, _ = r.read(a)
        assert (
            s == row["observedRows"] and source_digest(a) == row["sourceRgbShaAtStart"]
        ), q
        f = raster(q / "final-screen.png")
        assert (source_digest(f) == source_digest(a)) == row["sourceUnchanged"], q
        actual = {}
        for i in range(2):
            v = r.number(f, i)
            if v is not None:
                actual[f"H{i + 2}"] = v
        assert actual == row["actualVisibleValues"], q
        assert (
            all(r.blank(f, i) for i in range(2, 8)) == row["otherOutputCellsBlank"]
        ), q
        assert grade(row, labels[row["id"]]) == {
            k: row[k] for k in grade(row, labels[row["id"]])
        }, q
        for h in row["history"]:
            cell = h["ticket"]["cell"]
            i = int(cell[1]) - 2
            if h["ok"]:
                assert r.selection(raster(q / f"selected-{cell}.png"), i), q
                post = raster(q / f"result-{cell}.png")
                assert source_digest(post) == source_digest(a), q
                assert (
                    r.number(post, i)
                    == h["actualVisibleNumber"]
                    == h["ticket"]["expected"]
                ), q
                macros += 1
        rows += 1
        success += row["success"]
    print(
        rows,
        "actual screenshot trial rows;",
        success,
        "strict successes;",
        macros,
        "verified actual formula edit screenshots; scores and labels verified",
    )


if __name__ == "__main__":
    verify()
