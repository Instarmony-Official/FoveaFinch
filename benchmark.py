"""Frozen identical tickets: isolates the observation/actuation tradeoff, not LLM ability."""

from pathlib import Path
import json, os, time
from playwright.sync_api import sync_playwright
from e2e import OUT, ROOT, URL, stats, save


def run():
    with sync_playwright() as pw:
        b = pw.chromium.launch(
            channel=os.getenv("FOVEA_BROWSER", "chrome"), headless=True
        )
        p = b.new_page()
        p.goto(URL)
        p.add_script_tag(path=ROOT / "bench.js")
        rows = []
        start = time.perf_counter()
        for seed in range(27, 43):
            for period in [0, 1000 / 60, 100, 250, 500]:
                rows.append(
                    p.evaluate(
                        "args => runBench(...args)", [seed, period, ["coral", "teal"]]
                    )
                )
        by = []
        for period in [0, 1000 / 60, 100, 250, 500]:
            rr = [r for r in rows if r["periodMs"] == period]
            sm = lambda k: sum(r[k] for r in rr)
            by.append(
                {
                    "policy": "adaptive" if period == 0 else "fixed",
                    "sampleEveryMs": None if period == 0 else round(period, 2),
                    "seeds": len(rr),
                    "opportunities": sm("opportunities"),
                    "success": sm("successfulWindows"),
                    "wrong": sm("wrong"),
                    "actions": sm("actions"),
                    "scans": sm("scans"),
                    "reactionMs": stats(sum([x["reactionMs"] for x in rr], [])),
                    "scanWallMs": stats(sum([x["scanWallMs"] for x in rr], [])),
                }
            )
        save(
            "benchmark.json",
            {
                "seeds": [27, 42],
                "durationSec": 13.3,
                "simulationHz": 60,
                "testedPlan": ["coral", "teal"],
                "wallSec": round(time.perf_counter() - start, 1),
                "results": by,
                "perSeed": [
                    {k: v for k, v in r.items() if k != "scanWallMs"} for r in rows
                ],
            },
        )
        print(by, flush=True)
        b.close()


if __name__ == "__main__":
    run()
