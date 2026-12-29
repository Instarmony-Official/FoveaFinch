"""One full-budget local 8B pass over twelve independent instructions. No labels in inference."""

import argparse, json, time
from pathlib import Path
from .freeze import verify
from .prompts import DIRECT
from .schema import parse
from .runtime import (
    Runtime,
    failed,
    MODEL,
    RUNNER,
    MAX_TOKENS,
    CONTEXT,
    REQUEST_SECONDS,
)

ROOT = Path(__file__).resolve().parents[1]


def save(name, obj):
    (ROOT / "proof" / name).write_text(
        json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf8"
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--backend", choices=["8b", "4b"], default="8b")
    a = p.parse_args()
    f = verify()
    # Copy ONLY instruction and IDs into inference jobs; no fixture, expected answer or labels.
    jobs = [
        {k: x[k] for k in ("id", "instruction", "language", "category")}
        for x in json.loads(
            (ROOT / "dispatch_lab/holdout.json").read_text(encoding="utf8")
        )
    ]
    start = time.perf_counter()
    budget = 1560 if a.backend == "8b" else 300
    deadline = start + budget
    result = {
        "backend": a.backend,
        "model": MODEL if a.backend == "8b" else "Qwen3-4B-Instruct-2507 BF16",
        "runtime": RUNNER if a.backend == "8b" else "Transformers",
        "maxOutputTokens": MAX_TOKENS if a.backend == "8b" else 128,
        "context": CONTEXT if a.backend == "8b" else None,
        "thinkingRequested": a.backend == "8b",
        "budgetSeconds": budget,
        "holdoutSha256": f["authorSha256"],
        "comparisonIds": f["comparisonIds"],
        "rows": [],
    }

    def record(job, r):
        actual, disposition = parse(r["raw"])
        row = {**job, **r, "actual": actual, "disposition": disposition}
        result["rows"].append(row)
        result["totalWallMs"] = round((time.perf_counter() - start) * 1000, 2)
        save("dispatch-" + a.backend + "-unscored.json", result)
        print(
            a.backend,
            len(result["rows"]),
            "/",
            len(jobs),
            "finish",
            row["finish"],
            "elapsedMs",
            row["elapsedMs"],
            flush=True,
        )

    def remaining():
        done = {r["id"] for r in result["rows"]}
        for j in jobs:
            if j["id"] not in done:
                record(
                    j,
                    dict(
                        raw="",
                        reasoning="",
                        finish="unrun_budget_or_runtime",
                        elapsedMs=0,
                        inputTokens=None,
                        outputTokens=None,
                    ),
                )

    try:
        if a.backend == "8b":
            with Runtime("compile") as rt:
                result["initializationMs"] = rt.init_ms
                result["warmup"] = rt.infer(
                    DIRECT,
                    "Latest user instruction:\nComplete exactly two tasks, any category, keep one energy, prioritize greatest total value.",
                )
                for j in jobs:
                    if deadline - time.perf_counter() < REQUEST_SECONDS:
                        break
                    t = time.perf_counter()
                    try:
                        r = rt.infer(
                            DIRECT, "Latest user instruction:\n" + j["instruction"]
                        )
                    except Exception as exc:
                        record(j, failed(exc, t))
                        break
                    record(j, r)
        else:
            from compiler_lab.engine import Engine

            t = time.perf_counter()
            engine = Engine()
            result["initializationMs"] = round((time.perf_counter() - t) * 1000, 2)

            def ask(i, text):
                r = engine.run(
                    [(i, DIRECT, "Latest user instruction:\n" + text)], "dispatch", 128
                )[0]
                return dict(
                    raw=r["raw"],
                    reasoning="",
                    finish="length" if r["outputTokens"] >= 128 else "stop",
                    elapsedMs=r["elapsedMs"],
                    inputTokens=r["inputTokens"],
                    outputTokens=r["outputTokens"],
                    generationMs=r["generationMs"],
                )

            result["warmup"] = ask(
                "warm",
                "Complete exactly two tasks, any category, keep one energy, prioritize greatest total value.",
            )
            for j in jobs:
                if deadline - time.perf_counter() < 45:
                    break
                t = time.perf_counter()
                try:
                    record(j, ask(j["id"], j["instruction"]))
                except Exception as exc:
                    record(j, failed(exc, t))
                    break
    except Exception as exc:
        result["runtimeError"] = type(exc).__name__
        print("runtime stopped:", type(exc).__name__, flush=True)
    finally:
        remaining()


if __name__ == "__main__":
    main()
