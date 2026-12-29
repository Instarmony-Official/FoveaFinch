"""Independently re-check archived actual frames, labels, scores and timing overlap."""

import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image
from sheet_lab.vision import Reader, Vision, source_digest
from .contracts import CELLS
from .development import grade
from .score import score

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs/sheetflow"


def raster(p):
    with Image.open(p) as im:
        return np.array(im.convert("RGB"))


def verify():
    raw = json.loads((DOC / "formal-raw.json").read_text(encoding="utf8"))
    assert score(raw) == json.loads(
        (DOC / "formal-scored.json").read_text(encoding="utf8")
    )
    lp = DOC / "author/formal-labels.json"
    assert (
        hashlib.sha256(lp.read_bytes()).hexdigest()
        == raw["registration"]["labelSha256"]
    )
    labels = {j["id"]: j for j in json.loads(lp.read_text(encoding="utf8"))}
    tasks = {
        j["id"]: j
        for j in json.loads(
            (DOC / "author/formal-input.json").read_text(encoding="utf8")
        )
    }
    reader = Reader()
    reader.ocr = Vision().ocr
    nr = edits = clears = source_events = overlap = 0
    for r in raw["rows"]:
        if r["status"] != "attempted":
            continue
        folder = DOC / "formal-evidence" / f"{r['id']}-{r['mode']}"
        f = raster(folder / "initial-screen.png")
        rows, _ = reader.read(f)
        assert (
            rows == tasks[r["id"]]["rows"] and source_digest(f) == r["initialSourceSha"]
        ), folder
        final = raster(folder / "final-screen.png")
        end, _ = reader.read(final)
        assert (
            end == r["finalObservedRows"]
            and source_digest(final) == r["finalSourceSha"]
        ), folder
        vals = {}
        for i, c in enumerate(CELLS):
            v = reader.number(final, i)
            if v is not None:
                vals[c] = v
        assert vals == r["actualValues"], folder
        assert (
            all(reader.blank(final, i) for i in range(4, 8))
            == r["outsideOutputCellsBlank"]
        ), folder
        g = grade(r, tasks[r["id"]], labels[r["id"]])
        assert all(r.get(k) == v for k, v in g.items()), folder
        for e in r["events"]:
            if e["kind"] == "source":
                f = raster(folder / f"event-{e['event']}-source.png")
                rr, _ = reader.read(f)
                assert rr == e["observedRows"] and source_digest(f) == e["sourceSha"], (
                    folder
                )
                source_events += 1
        actual_overlaps = []
        for i, h in enumerate(r["history"], 1):
            cell = h["cell"]
            j = int(cell[1]) - 2
            if h["ok"] and h["kind"] == "formula":
                selected = raster(folder / f"selected-{i:02d}-{cell}.png")
                assert reader.selection(selected, j), (folder, i)
                after = raster(folder / f"result-{i:02d}-{cell}.png")
                assert (
                    source_digest(after) == h["sourceSha"]
                    and reader.number(after, j)
                    == h["actual"]
                    == h["ticket"]["expected"]
                ), (folder, i)
                edits += 1
            if h["ok"] and h["kind"] == "revoke" and h["inputCount"]:
                after = raster(folder / f"revoke-{i:02d}-{cell}.png")
                assert reader.blank(after, j), (folder, i)
                clears += 1
            fm = h.get("firstInputMs")
            if fm is not None:
                ids = [
                    q["requestId"]
                    for q in r["requests"]
                    if q["sentMs"] <= fm < q["receivedMs"]
                ]
                if ids:
                    actual_overlaps.append(
                        {
                            "historyIndex": i - 1,
                            "kind": h["kind"],
                            "cell": cell,
                            "firstInputMs": fm,
                            "actualOverlappingRequestIds": ids,
                            "sourceEvent": h.get("sourceEvent"),
                        }
                    )
        assert actual_overlaps == r["actualInputModelOverlap"], folder
        overlap += len(actual_overlaps)
        nr += 1
    print(
        nr,
        "real screenshot trial rows,",
        edits,
        "verified real formula edits,",
        clears,
        "actual obsolete output clears,",
        source_events,
        "source event screenshots,",
        overlap,
        "actual input/model overlaps; scores and independent labels verified",
    )


if __name__ == "__main__":
    verify()
