"""Development-only calibration on six independently labelled goals; no model calls."""

import argparse
import json
import time
from .host import ROOT
from .vision import Reader, Vision
from .trial import trial, grade


def run(label):
    where = ROOT / "proof/sheet-development" / label
    where.mkdir(parents=True, exist_ok=False)
    tasks = json.loads(
        (ROOT / "docs/sheet/author/dev-input.json").read_text(encoding="utf8")
    )
    labs = {
        r["id"]: r
        for r in json.loads(
            (ROOT / "proof/sheet-author/dev-labels.json").read_text(encoding="utf8")
        )
    }
    t = time.perf_counter()
    reader = Reader()
    reader.ocr = Vision().ocr
    init = 1000 * (time.perf_counter() - t)
    rows = []
    for j in tasks:
        for m in ("fast", "reference"):
            try:
                r = trial(
                    j,
                    m,
                    where / f"{j['id']}-{m}",
                    reader,
                    reference=labs[j["id"]]["contract"],
                )
            except Exception as exc:
                r = {
                    "id": j["id"],
                    "mode": m,
                    "status": "attempted_error",
                    "errorType": type(exc).__name__,
                }
            r.update(grade(r, labs[j["id"]]))
            rows.append(r)
            (where / "results.json").write_text(
                json.dumps(
                    {
                        "readerInitMs": init,
                        "actualStudyWallMs": 1000 * (time.perf_counter() - t),
                        "rows": rows,
                    },
                    indent=2,
                    ensure_ascii=False,
                ),
                encoding="utf8",
            )
            print(j["id"], m, "success", r["success"], flush=True)
    print(
        "DEV",
        {
            m: sum(r["success"] for r in rows if r["mode"] == m)
            for m in ("fast", "reference")
        },
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--run", required=True)
    a = p.parse_args()
    if not a.run.isalnum():
        p.error("new alphanumeric label")
    run(a.run)
