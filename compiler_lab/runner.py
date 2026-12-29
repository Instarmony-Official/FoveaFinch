"""Model-facing runner sees instructions/IDs only. It writes raw results; scoring is separate."""

import argparse, json, time, hashlib, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
from .engine import Engine
from . import prompts as P
from .schema import parse, order_parse, textures_parse, compose
from .metrics import serial_ids

METHODS = ("single", "review", "decompose")


def user(case):
    return "Latest user instruction:\n" + case["instruction"]


def jobs(group, system):
    return [(c["id"], system, user(c)) for c in group]


def final(case, method, calls, value, disposition, timing, info=None):
    return dict(
        id=case["id"],
        category=case["category"],
        language=case["language"],
        method=method,
        timingGroup=timing,
        actual=value,
        disposition=disposition,
        calls=calls,
        inputTokens=sum(c["inputTokens"] for c in calls),
        outputTokens=sum(c["outputTokens"] for c in calls),
        logicalMs=round(sum(c["elapsedMs"] for c in calls), 2),
        generationBatchMs=round(sum(c["generationMs"] for c in calls), 2),
        **(info or {}),
    )


def adjudicate(engine, group, raws, stage):
    pairs = [
        (
            case["id"],
            (
                getattr(P, "REVIEW_ADJUDICATE", None)
                if stage == "review_adjudicate"
                else getattr(P, "DECOMP_ADJUDICATE", None)
            )
            or P.ADJUDICATE,
            user(case)
            + "\nProposal A (fallible): "
            + a[:1200]
            + "\nProposal B (fallible): "
            + b[:1200],
        )
        for case, (a, b) in zip(group, raws)
    ]
    return engine.run(pairs, stage, 120)


def direct_review(engine, group, timing):
    singles = engine.run(jobs(group, P.DIRECT), "direct", 120)
    seconds = engine.run(jobs(group, P.INDEPENDENT), "independent", 120)
    rows = []
    todo = []
    raws = []
    states = {}
    for c, a, b in zip(group, singles, seconds):
        x, dx = parse(a["raw"])
        y, dy = parse(b["raw"])
        rows.append(final(c, "single", [a], x, dx, timing))
        agree = x is not None and x == y
        if agree:
            d = "guard_infeasible" if "guard_infeasible" in (dx, dy) else "valid"
            rows.append(final(c, "review", [a, b], x, d, timing, dict(agreement=True)))
        else:
            todo.append(c)
            raws.append((a["raw"], b["raw"]))
            states[c["id"]] = (a, b)
    rs = adjudicate(engine, todo, raws, "review_adjudicate")
    for c, z in zip(todo, rs):
        a, b = states[c["id"]]
        x, d = parse(z["raw"])
        rows.append(final(c, "review", [a, b, z], x, d, timing, dict(agreement=False)))
    return rows


def decomposed(engine, group, timing):
    order = engine.run(jobs(group, P.ORDER), "order_projection", 64)
    textures = engine.run(jobs(group, P.TEXTURES), "texture_projection", 115)
    rows = []
    todo = []
    raws = []
    states = {}
    for c, a, b in zip(group, order, textures):
        x = order_parse(a["raw"])
        y = textures_parse(b["raw"])
        z, d = compose(x, y)
        if z is not None:
            rows.append(
                final(c, "decompose", [a, b], z, d, timing, dict(agreement=True))
            )
        else:
            todo.append(c)
            raws.append((a["raw"], b["raw"]))
            states[c["id"]] = (a, b)
    for c, z in zip(todo, adjudicate(engine, todo, raws, "decompose_adjudicate")):
        a, b = states[c["id"]]
        x, d = parse(z["raw"])
        rows.append(
            final(c, "decompose", [a, b, z], x, d, timing, dict(agreement=False))
        )
    return rows


def validate_frozen():
    d = ROOT / "compiler_lab"
    freeze = json.loads((d / "freeze.json").read_text(encoding="utf8"))
    for n, h in freeze["files"].items():
        if hashlib.sha256((d / n).read_bytes()).hexdigest() != h:
            raise RuntimeError("frozen file differs: " + n)
    return freeze


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--suite", choices=["dev", "holdout"], required=True)
    p.add_argument("--name", default=None)
    p.add_argument(
        "--dev-ids",
        default=None,
        help="optional comma-separated development subset only",
    )
    p.add_argument("--max-wall-minutes", type=float, default=45)
    a = p.parse_args()
    if a.dev_ids and a.suite != "dev":
        p.error("subsets may only be selected for development")
    if a.max_wall_minutes <= 0 or a.max_wall_minutes > 60:
        p.error("wall budget must be in (0,60]")
    freeze = validate_frozen()
    # Immediately discard all reference labels before any prompt/model path.
    requests = [
        {k: r[k] for k in ("id", "category", "language", "instruction")}
        for r in json.loads(
            (ROOT / "compiler_lab" / (a.suite + ".json")).read_text(encoding="utf8")
        )
    ]
    if a.dev_ids:
        wanted = set(a.dev_ids.split(","))
        requests = [r for r in requests if r["id"] in wanted]
        if {r["id"] for r in requests} != wanted:
            p.error("unknown development ids")
    selected = set(freeze["serialIds"]) if a.suite == "holdout" else set()
    groups = [([c], "serial") for c in requests if c["id"] in selected]
    batched = [c for c in requests if c["id"] not in selected]
    groups.extend((batched[i : i + 4], "batched") for i in range(0, len(batched), 4))
    start = time.perf_counter()
    engine = Engine()
    init = round((time.perf_counter() - start) * 1000, 2)
    # Distinct synthetic warmup, not from either evaluation set. Check actual batching before the benchmark.
    warm = [(f"warm{i}", P.DIRECT, "Photograph one plain circle.") for i in range(4)]
    engine.run(warm, "warmup_batch_four", 90)
    print(
        "loaded 4B",
        init,
        "ms; warmup actual batch",
        engine.batches[-1]["wallMs"],
        "ms; groups",
        len(groups),
        flush=True,
    )
    rows = []
    path = ROOT / "proof" / (a.name or f"compiler-{a.suite}-unscored.json")
    if a.suite == "holdout" and path.exists():
        raise RuntimeError(
            "Refusing to overwrite a holdout run. Retests require a new preregistered holdout."
        )

    prompt_hash = hashlib.sha256(
        (ROOT / "compiler_lab/prompts.py").read_bytes()
    ).hexdigest()
    effective = {
        k: hashlib.sha256(getattr(P, k).encode()).hexdigest()
        for k in ("DIRECT", "INDEPENDENT", "ORDER", "TEXTURES")
    }
    effective["REVIEW_ADJUDICATE"] = hashlib.sha256(
        (getattr(P, "REVIEW_ADJUDICATE", None) or getattr(P, "ADJUDICATE")).encode()
    ).hexdigest()
    effective["DECOMP_ADJUDICATE"] = hashlib.sha256(
        (getattr(P, "DECOMP_ADJUDICATE", None) or getattr(P, "ADJUDICATE")).encode()
    ).hexdigest()
    if a.suite == "holdout":
        manifest = json.loads(
            (ROOT / "compiler_lab/method-freeze.json").read_text(encoding="utf8")
        )
        if manifest["promptTextSha256"] != effective:
            raise RuntimeError("effective prompt differs from frozen methods")
        for name, digest in manifest["fileSha256"].items():
            if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
                raise RuntimeError("method file differs: " + name)

    for i, (group, timing) in enumerate(groups):
        if time.perf_counter() - start > a.max_wall_minutes * 60:
            raise RuntimeError(
                "bounded suite wall budget exhausted; raw partial output retained"
            )
        for run in (
            [direct_review, decomposed] if i % 2 == 0 else [decomposed, direct_review]
        ):
            rows.extend(run(engine, group, timing))
        data = dict(
            suite=a.suite,
            methods=list(METHODS),
            frozenHoldout=freeze["independentAuthorSha256"],
            promptSha256=prompt_hash,
            promptTextSha256=effective,
            model="Qwen3-4B-Instruct-2507",
            device=engine.state["device"],
            initialLoadWallMs=init,
            physicalBatches=engine.batches,
            physicalElapsedMs=round((time.perf_counter() - start) * 1000, 2),
            expectedCaseCount=len(requests),
            rows=rows,
        )
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")
        print(
            "group",
            i + 1,
            "/",
            len(groups),
            timing,
            "cases completed",
            len(rows) // 3,
            "physical batches",
            len(engine.batches),
            flush=True,
        )
    print("Done. Unscored output", path.name, flush=True)


if __name__ == "__main__":
    main()
