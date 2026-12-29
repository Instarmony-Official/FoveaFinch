"""A bounded idle/loaded/concurrent profiling diagnostic on one dev scene.

The full native 8B request is unrelated to any gate answer and is never used
for action. Only no-op observations occur; one runtime/request at a time.
"""

import json, time, concurrent.futures
from pathlib import Path
from miniwob_lab.vision import Vision
from miniwob_lab.executor import Executor
from dispatch_lab.runtime import Runtime
from .harness import Task, measure_browser

OUT = Path(__file__).resolve().parents[1] / "proof/deadline-profile"


def trial(v, mode, pool=None, rt=None):
    with measure_browser() as times, Task("click-checkboxes-transfer", 202) as e:
        x = Executor(e, v)
        future = None
        if pool:
            future = pool.submit(
                rt.infer,
                "You are a careful assistant.",
                "Explain the tradeoffs between exact pixel cache invalidation and lossy hashing for a fictional local UI. Give a rigorous analysis.",
            )
        sample = []
        for i in range(4):
            if i and not x.poll():
                break
            f = e.observe()
            a = time.perf_counter()
            view = v.observe(f)  # intentionally force uncached, same frame
            wall = (time.perf_counter() - a) * 1000
            a = time.perf_counter()
            payload = json.dumps(
                {"utterance": f.utterance, "visual": view}, separators=(",", ":")
            )
            serial = (time.perf_counter() - a) * 1000
            sample.append(
                {
                    "ocrWallMs": wall,
                    "serializationMs": serial,
                    "jsonBytes": len(payload.encode("utf8")),
                    "duringRequest": future is not None and not future.done(),
                }
            )
        row = {"mode": mode, "browser": times, "samples": sample, "trace": e.result()}
    if future:
        result = future.result(timeout=175)
        row["probeRequest"] = {
            k: result[k] for k in ("finish", "elapsedMs", "inputTokens", "outputTokens")
        }
    return row


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    v = Vision()
    rows = [trial(v, "noRuntime")]
    (OUT / "contention.json").write_text(json.dumps(rows, indent=2), encoding="utf8")
    with Runtime("deadline-profile") as rt:
        rows.append(trial(v, "loadedIdle"))
        (OUT / "contention.json").write_text(
            json.dumps(rows, indent=2), encoding="utf8"
        )
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            rows.append(trial(v, "loadedConcurrent", pool, rt))
    (OUT / "contention.json").write_text(json.dumps(rows, indent=2), encoding="utf8")
    for r in rows:
        print(r["mode"], r["samples"], flush=True)


if __name__ == "__main__":
    main()
