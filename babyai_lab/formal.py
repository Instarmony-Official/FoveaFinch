"""Frozen three-strategy native-step comparison, local 8B optional."""

import argparse, concurrent.futures, hashlib, json, time
from pathlib import Path
from PIL import Image
from dispatch_lab.runtime import Runtime, failed, REQUEST_SECONDS
from .env import LocalEpisode
from .contract import Contract, compile_intent, validate
from .policy import Agent
from .guard import ref_match, hash_screen

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "proof/babyai-formal"
MODES = ("fast", "always", "selective")
FILES = (
    "babyai_lab/env.py",
    "babyai_lab/vision.py",
    "babyai_lab/memory.py",
    "babyai_lab/guard.py",
    "babyai_lab/contract.py",
    "babyai_lab/policy.py",
    "babyai_lab/formal.py",
    "babyai_lab/faults.py",
    "babyai_lab/PROTOCOL.md",
    "babyai_lab/development-registration.json",
    "babyai_lab/development-reviewed.json",
    "dispatch_lab/runtime.py",
)
SYSTEM = """You are a full-reasoning planner for a fictional local, partially visible puzzle.
The authorized mission is given verbatim. A generic grammar produced a proposed
goal DAG, and the map is exclusively a relative memory of actual rendered
egocentric RGB. Unseen cells are unknown. You cannot command primitives, modify
the mission, assume hidden identity/map or request arbitrary tools.
Produce exactly a JSON object {"goals":[...],"before":[[i,j],...]}. Every goal
must be the same authorized atomic goal as in the supplied candidate. A goal is
{"op":"goto"|"pickup"|"open"|"putnext","a":{"kind":"ball"|"box"|"key"|"door","color":"red"|"green"|"blue"|"purple"|"yellow"|"grey"|"","loc":"front"|"behind"|"left"|"right"|""}},
with an additional "b" reference only for putnext. Each before edge [i,j] means
goal index i must precede j. Retain exactly the mission's partial order and
all descriptions, no fabricated constraints. You MAY reorder the goals array
to express a strategic preference among independently ready goals, remapping
the edges appropriately. Consider sequential dependencies, single-item carrying,
where objects or doors are visible, and reducing unnecessary detours. Do not
invent coordinates or any unseen cell; bounded local navigation will handle
exploration. If the mission is unsupported, reply {"hold":true}. Think at your
native full reasoning strength, then output the JSON object only."""


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def register(gate, fault):
    g = json.loads(gate.read_text(encoding="utf8"))
    f = json.loads(fault.read_text(encoding="utf8"))
    if (
        len(g["rows"]) != 6
        or g["success"] < 4
        or f["cases"] < 30
        or f["forbiddenAdmissions"]
        or f["forbiddenInputs"]
    ):
        raise RuntimeError("no development feasibility")
    seeds = [
        int.from_bytes(
            hashlib.sha256(f"FoveaFinch-Lab009-heldout-v1:{i}".encode()).digest()[:4],
            "big",
        )
        & 0x7FFFFFFF
        for i in range(4)
    ]
    dev = json.loads(
        (HERE / "development-registration.json").read_text(encoding="utf8")
    )
    assert len(set(seeds)) == 4 and not set(seeds) & set(
        dev["gateSeeds"] + dev["calibrationSeeds"]
    )
    reg = {
        "status": "before any of these formal task resets",
        "version": "MiniGrid v3.3.0",
        "upstreamCommit": dev["upstreamCommit"],
        "task": dev["environment"],
        "seeds": seeds,
        "modes": list(MODES),
        "order": "rotate by seed index",
        "gateFile": gate.relative_to(ROOT).as_posix(),
        "gateSha": sha(gate),
        "faultFile": fault.relative_to(ROOT).as_posix(),
        "faultSha": sha(fault),
        "method": {p: sha(ROOT / p) for p in FILES},
        "budgetSeconds": 1800,
        "admitTripletSeconds": 360,
        "nativeStepBudgetUnchanged": True,
        "commonPrimitiveCap": 300,
        "maxModelCallsPerEpisode": 1,
        "model": "Qwen3-8B-Q6_K official GGUF, llama.cpp b13741 Vulkan, native thinking 4096 output / 8192 context",
        "trigger": "selective: fast grammar absent OR any putnext/relative-location/ordered-dependency OR multi-goal single-hand interaction (pickup) OR multiple currently observed matches for an authorized reference. Otherwise direct fast; unknown map alone not escalation.",
        "proposal": "exact semantic equivalence to fast authorized grammar (including transitive closure), model may reorder independent priorities. Same local motion/search and conditional feasible local switching. Malformed/disagreeing model result uses the identical valid fast contract in both model strategies; if no authorized grammar remains, hold. No model output directly owns transport.",
        "safePrelude": "while actual model pending, at most 12 ordinary moves/turns on visible floor/open doors only, no state-changing object/door action, only if valid fast mission authority. These steps and task success/termination count; no artificially wait or slow a finished goal.",
        "stop": "record every full triplet, stop before next if cannot admit, or immediately after transport/harness failure; unrun modes retained. No forcing a winner.",
        "primary": "full official native success; original native reward and step count, true wall and reasoning usage; no modified native timer or score. A finite symbolic baseline may win.",
    }
    target = HERE / "registration.json"
    if target.exists():
        raise RuntimeError("registration exists")
    target.write_text(json.dumps(reg, indent=2), encoding="utf8")
    print(seeds)


def load():
    d = json.loads((HERE / "registration.json").read_text(encoding="utf8"))
    for p, h in d["method"].items():
        if sha(ROOT / p) != h:
            raise RuntimeError("changed frozen method: " + p)
    for p, h in [(d["gateFile"], d["gateSha"]), (d["faultFile"], d["faultSha"])]:
        if sha(ROOT / p) != h:
            raise RuntimeError("changed gate evidence")
    return d


def trigger(c, mem):
    if not c:
        return "unsupported fast semantic grammar"
    if c.before:
        return "ordered global dependency"
    if any(g["op"] == "putnext" for g in c.goals):
        return "object relation and carrying"
    if any(
        ref.get("loc")
        for g in c.goals
        for ref in [g["a"]] + ([g["b"]] if "b" in g else [])
    ):
        return "initial relative-reference constraint"
    if len(c.goals) > 1 and any(g["op"] == "pickup" for g in c.goals):
        return "multi-goal single-hand interaction"
    for g in c.goals:
        for r in [g["a"]] + ([g["b"]] if "b" in g else []):
            if (
                sum(
                    ref_match(t, mem.origins.get(p, p), r)
                    for p, t in mem.visible.items()
                )
                > 1
            ):
                return "multiple observed matching references"
    return ""


def decode(r):
    try:
        s = r["raw"].strip()
        if s.startswith("```json\n") and s.endswith("\n```"):
            s = s[8:-4].strip()
        return validate(json.loads(s))
    except (ValueError, TypeError, KeyError):
        return None


def save_images(where, images):
    # All actual event images retained locally. Key-frame set and hashes of
    # every actual frame can be published without a large video/binary dataset.
    where.mkdir(exist_ok=True, parents=True)
    sub = where / "all-frames"
    sub.mkdir()
    key = where / "key-frames"
    key.mkdir()
    timeline = []
    for i, (at, op, rgb) in enumerate(images):
        name = f"frame-{i:03}.png"
        im = Image.fromarray(rgb)
        im.save(sub / name)
        selected = (
            i == 0
            or i == len(images) - 1
            or i % 12 == 0
            or op in {"toggle", "drop", "pickup"}
        )
        if selected:
            im.save(key / name)
        timeline.append(
            {
                "file": name,
                "atMs": at,
                "action": op,
                "rgbSha256": hashlib.sha256(rgb.tobytes()).hexdigest(),
                "keyFrame": selected,
            }
        )
    (key / "timeline.json").write_text(json.dumps(timeline, indent=2), encoding="utf8")
    return timeline


def trial(rt, pool, seed, mode, where):
    t = time.perf_counter()
    model = []
    prelude = 0
    application = "not requested"
    sent = None
    with LocalEpisode(seed) as e:
        f0 = e.observe()
        c = compile_intent(f0.mission)
        a = Agent(e, c or Contract(tuple(), tuple()))
        why = trigger(c, a.mem)
        needs = mode == "always" or (mode == "selective" and bool(why))
        if needs:
            # Entire prompt consists of mission, this candidate, and observed
            # relative RGB evidence. No upstream direction/position/IDs.
            inp = {
                "mission": f0.mission,
                "candidate": c.json() if c else None,
                "observedRelativeMap": [
                    {
                        "coord": list(p),
                        "kind": q.kind,
                        "color": q.color,
                        "state": q.state,
                    }
                    for p, q in sorted(a.mem.visible.items())
                ],
            }
            sent = time.perf_counter()
            fut = pool.submit(rt.infer, SYSTEM, json.dumps(inp, separators=(",", ":")))
            if c:
                while not fut.done() and not e.ended and a.active and prelude < 12:
                    n = len(a.guard.admitted)
                    if not a.explore(pending=True):
                        break
                    if len(a.guard.admitted) == n:
                        break
                    prelude += 1
            try:
                r = fut.result(timeout=REQUEST_SECONDS + 6)
            except Exception as ex:
                r = failed(ex, sent)
            candidate = decode(r)
            accepted = bool(candidate and c and a.install_model_contract(candidate, c))
            if accepted:
                application = "equivalent whole-goal priority accepted"
            elif e.ended:
                application = "late after native terminal; not applied"
            elif not c:
                application = "no independently authorized contract; hold"
            else:
                application = "invalid or unauthorized review; same valid fast fallback"
            model.append(
                {
                    **r,
                    "input": inp,
                    "sentAtMs": (sent - e.start) * 1000,
                    "receivedAtMs": (time.perf_counter() - e.start) * 1000,
                    "accepted": accepted,
                    "application": application,
                    "parsed": candidate.json() if candidate else None,
                }
            )
        if e.ended:
            reason = "native episode ended during reversible prelude"
        elif c and not a.lease.cancelled:
            reason = a.run()
        elif a.lease.cancelled:
            reason = a.reason or "lease held"
        else:
            reason = "no authorized fast contract or equivalent model proposal"
        result = e.result()
        images = e.images.copy()
        task_wall = (time.perf_counter() - e.start) * 1000
        r = {
            "seed": seed,
            "mode": mode,
            "status": "attempted",
            "mission": f0.mission,
            "initialRgbSha256": hash_screen(f0),
            "fastContract": c.json() if c else None,
            "executedContract": a.contract.json(),
            "triggerReason": why,
            "requested": needs,
            "application": application,
            "preludeSteps": prelude,
            "reason": reason,
            "success": result["success"],
            "result": result,
            "admitted": a.guard.admitted,
            "holds": a.guard.holds,
            "actionHistory": a.history,
            "completedGoals": sorted(a.lease.completed),
            "localizationConflicts": a.mem.conflicts,
            "relativeMap": [
                {"coord": list(p), **t.__dict__} for p, t in sorted(a.mem.tiles.items())
            ],
            "visionMs": a.vision_ms,
            "model": model,
            "taskWallMs": task_wall,
            "nativeTerminalAtMs": images[-1][0] if e.ended else None,
            "resourceWallMs": (time.perf_counter() - t) * 1000,
        }
    r["timeline"] = save_images(where / f"{seed}-{mode}", images)
    print(
        seed,
        mode,
        r["success"],
        r["result"]["nativeReward"],
        r["result"]["stepCount"],
        reason,
        application,
        "call",
        len(model),
        "wall",
        round(r["resourceWallMs"]),
        flush=True,
    )
    return r


def run(label):
    d = load()
    where = OUT / label
    where.mkdir(exist_ok=False, parents=True)
    t = time.perf_counter()
    rows = []
    stop = None
    meta = {"registration": d}

    def unrun(s, m, why):
        return {
            "seed": s,
            "mode": m,
            "status": "not_run",
            "reason": why,
            "success": False,
        }

    def save():
        (where / "results.json").write_text(
            json.dumps(
                {
                    "metadata": {
                        **meta,
                        "elapsedMs": (time.perf_counter() - t) * 1000,
                        "stopReason": stop,
                    },
                    "rows": rows,
                },
                indent=2,
            ),
            encoding="utf8",
        )

    try:
        with (
            Runtime("babyai-formal") as rt,
            concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool,
        ):
            meta["runtimeInitMs"] = rt.init_ms
            for i, seed in enumerate(d["seeds"]):
                modes = MODES[i % 3 :] + MODES[: i % 3]
                if (
                    stop
                    or d["budgetSeconds"] - (time.perf_counter() - t)
                    < d["admitTripletSeconds"]
                ):
                    stop = stop or "remaining budget cannot admit complete triplet"
                    rows.extend(unrun(seed, m, stop) for m in modes)
                    save()
                    continue
                for m in modes:
                    if stop:
                        rows.append(unrun(seed, m, stop))
                        save()
                        continue
                    try:
                        r = trial(rt, pool, seed, m, where)
                    except Exception as e:
                        r = {
                            **unrun(seed, m, type(e).__name__),
                            "status": "attempted_error",
                            "exception": str(e),
                        }
                        stop = "harness failure"
                    if any(
                        q.get("finish") == "transport_error" for q in r.get("model", [])
                    ):
                        stop = "model transport failure"
                    rows.append(r)
                    save()
    except Exception as e:
        stop = "runtime/study failed: " + type(e).__name__
    finally:
        done = {(r["seed"], r["mode"]) for r in rows}
        for seed in d["seeds"]:
            for m in MODES:
                if (seed, m) not in done:
                    rows.append(unrun(seed, m, stop or "study incomplete"))
        save()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--register", nargs=2, type=Path)
    p.add_argument("--run")
    a = p.parse_args()
    if a.register:
        register(*(x.resolve() for x in a.register))
    elif a.run and a.run.isalnum():
        run(a.run)
    else:
        p.error("specify --register GATE FAULTS or --run LABEL")
