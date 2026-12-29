"""Four comparable strategies. Pixel observations and bounded pointer only enter policy.
Scene time advances through each measured planner round-trip while unaffected valid slots
may keep executing. Evaluation never feeds world grade, event schedule or true goal to policy."""

import argparse, os, json, time, hashlib
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("MKL_NUM_THREADS", "2")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
from .world import DynamicWorld, HEADER
from .perception import see, signature
from .contracts import assignments, candidates, allowed, visible
from .model import compile_goal, choose
from .tasks import TASKS
import planner

ROOT = Path(__file__).resolve().parents[1]
DEADLINE = 38.0
STRATEGIES = ("fixed", "whole", "local", "symbolic")


def ids(c):
    return hashlib.sha256(json.dumps(c, ensure_ascii=False).encode()).hexdigest()[:16]


def eval_action(expected, idx, past, grade):
    slots, adj = expected
    actual = grade["actual"]
    valid = bool(
        idx < len(slots)
        and grade["inLight"]
        and grade["legal"]
        and actual
        and actual[0] == slots[idx][0]
        and actual[1] in slots[idx][1:]
        and (not adj or not past or past[-1] is not None and past[-1][1] != actual[1])
    )
    rank = slots[idx][1:].index(actual[1]) if valid else None
    return valid, rank


def episode(task_idx, mode, contract, initial_call, deadline=DEADLINE):
    task = TASKS[task_idx]
    world = DynamicWorld(task["seed"], task["events"])
    data = dict(
        task=task_idx,
        mode=mode,
        seed=task["seed"],
        goal=task["goal"],
        events=task["events"],
        expectedContract=task["expected"],
        compiledContract=contract,
        contractHash=ids(contract),
        contractMatches=contract == task["expected"],
        deadline=deadline,
        initialCall=initial_call,
        decisions=[],
        revocations=[],
        observedChanges=[],
        actions=[],
        repairs=[],
        discarded=0,
        scans=0,
    )
    clock0 = time.perf_counter()
    if contract is None:
        data.update(
            status="invalid compiled contract",
            success=False,
            sceneSec=0.0,
            correct=0,
            modelCalls=1,
            modelMs=initial_call["elapsedMs"],
            inputTokens=initial_call["inputTokens"],
            outputTokens=initial_call["outputTokens"],
            endToEndMs=initial_call["elapsedMs"],
        )
        return data
    slots, adj = contract
    n = len(slots)
    expected = task["expected"]
    v = see(world.frame(0))
    data["scans"] += 1
    sig = signature(v)
    options = assignments(contract, 0, v, [])
    if not options:
        data.update(
            status="infeasible initial contract",
            success=False,
            sceneSec=0.0,
            correct=0,
            modelCalls=1,
            modelMs=initial_call["elapsedMs"],
            inputTokens=initial_call["inputTokens"],
            outputTokens=initial_call["outputTokens"],
            endToEndMs=initial_call["elapsedMs"],
        )
        return data
    plan = list(options[0])
    data["initialPlan"] = plan.copy()
    versions = [1] * n
    armed = [True] * n
    past = []
    actual_past = []
    pending = None
    last = -100
    last_attempt = None
    t = 0.0
    read_ms = 0.0
    last_anchor = v["anchor"]
    last_change = 0
    status = "deadline"
    # Loop steps are a camera clock, not wall-clock replay; measured inference delay is charged to it.
    while t < deadline and len(past) < n:
        idx = len(past)
        wall = time.perf_counter()
        v = see(world.frame(t))
        read_ms += (time.perf_counter() - wall) * 1000
        data["scans"] += 1
        now_sig = signature(v)
        if now_sig != sig:
            before = set(sig[0])
            after = set(now_sig[0])
            data["observedChanges"].append(
                dict(
                    t=t,
                    removed=sorted(before - after),
                    added=sorted(after - before),
                    banFrom=sig[1],
                    banTo=now_sig[1],
                    safe=v["safe"],
                )
            )
            sig = now_sig
            last_attempt = None
            last_change = t
        if (
            v["anchor"] is not None
            and last_anchor is not None
            and abs(v["anchor"] - last_anchor) > 42
        ):
            data["observedChanges"].append(
                dict(t=t, railJump=[round(last_anchor, 1), round(v["anchor"], 1)])
            )
        last_anchor = v["anchor"]
        viable = assignments(contract, idx, v, past)
        remaining_plan = tuple(plan[idx:])
        whole_valid = remaining_plan in viable
        # Revoke ONLY invalid authority, with no need to see the hidden event time.
        for j in range(idx, n):
            target = plan[j]
            intrinsic = target in visible(v) and target[1] != v["ban"] and v["safe"]
            previous = (
                past[-1] if j == idx and past else plan[j - 1] if j > idx else None
            )
            context_valid = intrinsic and (
                not adj or previous is None or previous[1] != target[1]
            )
            if armed[j] and not context_valid:
                versions[j] += 1
                armed[j] = False
                data["revocations"].append(
                    dict(
                        t=t,
                        slot=j,
                        target=target,
                        version=versions[j],
                        reason="missing_or_forbidden_or_context",
                        affectedActive=j == idx,
                    )
                )
            elif not armed[j] and context_valid:
                # Reissue the SAME binding only after the predicate is visible again (even fixed mode).
                versions[j] += 1
                armed[j] = True
                data["repairs"].append(
                    dict(
                        t=t,
                        slot=j,
                        target=target,
                        version=versions[j],
                        method="revalidate_same",
                    )
                )
        # Commit a completed asynchronous model response using the current observation and prefix.
        if pending is not None and t + 1e-6 >= pending["ready"]:
            cand = pending["candidate"]
            k = pending["start"]
            residual = tuple(cand[idx - k :]) if cand is not None and idx >= k else None
            now_options = assignments(contract, idx, v, past)
            if residual is not None and residual in now_options:
                changed = []
                for j, q in enumerate(residual, start=idx):
                    if plan[j] != q or not armed[j]:
                        versions[j] += 1
                        changed.append(j)
                        plan[j] = q
                        armed[j] = True
                data["repairs"].append(
                    dict(
                        t=t,
                        method="model",
                        scope=pending["scope"],
                        committed=changed,
                        plan=plan[idx:].copy(),
                        sinceObservedSec=round(t - pending["trigger"], 4),
                    )
                )
            else:
                data["discarded"] += 1
                data["repairs"].append(
                    dict(
                        t=t,
                        method="reject_stale",
                        scope=pending["scope"],
                        candidate=cand,
                    )
                )
                # Do not retry an identical invalid proposal forever. A new observation or prefix may retry.
            pending = None
            viable = assignments(contract, idx, v, past)
            whole_valid = tuple(plan[idx:]) in viable
        # Only genuine infeasibility triggers repair. Both whole/local use the same options,
        # validation, and unchanged-slot concurrency. Single legal answer is deterministic.
        key = (idx, sig, tuple(plan[idx:]))
        if (
            mode != "fixed"
            and not whole_valid
            and viable
            and pending is None
            and last_attempt != key
            and len(data["decisions"]) < 4
        ):
            last_attempt = key
            opts, scope = candidates(mode, contract, idx, v, past, plan)
            if opts:
                if mode == "symbolic" or len(opts) == 1:
                    q = opts[0]
                    changed = []
                    for j, p in enumerate(q, start=idx):
                        if plan[j] != p or not armed[j]:
                            versions[j] += 1
                            plan[j] = p
                            armed[j] = True
                            changed.append(j)
                    data["repairs"].append(
                        dict(
                            t=t,
                            method="symbolic"
                            if mode == "symbolic"
                            else "entailed_singleton",
                            scope=scope,
                            committed=changed,
                            plan=plan[idx:].copy(),
                            sinceObservedSec=round(t - last_change, 4),
                            optionCount=len(opts),
                        )
                    )
                else:
                    q, c = choose(task["goal"], contract, idx, scope, opts, past)
                    c.update(
                        start=t,
                        ready=round(t + c["elapsedMs"] / 1000, 5),
                        prefix=past.copy(),
                        planSnapshot=plan[idx:].copy(),
                    )
                    data["decisions"].append(c)
                    pending = dict(
                        start=idx,
                        ready=c["ready"],
                        candidate=q,
                        scope=scope,
                        trigger=last_change,
                    )
        # Fresh visible legality guards, not replayed coordinates. No blanket pausing of
        # unaffected current slot just because a replan is in flight.
        target = plan[idx]
        anchor = v["anchor"]
        matches = [o for o in v["items"] if (o["shape"], o["pattern"]) == target]
        if (
            armed[idx]
            and len(matches) == 1
            and anchor is not None
            and allowed(contract, idx, target, v, past)
            and t - last >= 0.35
            and abs(matches[0]["x"] - anchor) <= 7
        ):
            o = matches[0]
            point = [o["x"], o["y"]]
            current_version = versions[idx]
            # Only external evaluation can see actual identity/location/rule.
            grade = world.grade(t, *point)
            ok, rank = eval_action(expected, idx, actual_past, grade)
            data["actions"].append(
                dict(
                    t=t,
                    slot=idx,
                    target=target,
                    pointer=point,
                    version=current_version,
                    pendingRepair=pending is not None,
                    valid=ok,
                    preferenceRank=rank,
                    **grade,
                )
            )
            past.append(target)
            actual_past.append(grade["actual"])
            last = t
            last_attempt = None
        # A robust fast watcher runs even during pending model time and while a slot is unavailable.
        t = round(t + 0.05, 5)
    good = sum(a["valid"] for a in data["actions"])
    count = len(expected[0])
    success = len(data["actions"]) == count and good == count
    if len(past) == n:
        status = "complete" if success else "incorrect_collection"
    # If a synchronous model call would finish after deadline its complete real cost is still included.
    all_calls = [initial_call] + data["decisions"]
    model_ms = sum(c["elapsedMs"] for c in all_calls)
    data.update(
        status=status,
        success=success,
        sceneSec=round(t, 3),
        initializationPreRollMs=initial_call["elapsedMs"],
        endToEndMs=round(t * 1000 + initial_call["elapsedMs"], 3),
        hostVisionMs=round(read_ms, 2),
        actualExperimentWallMs=round((time.perf_counter() - clock0) * 1000, 2),
        correct=good,
        modelCalls=len(all_calls),
        modelMs=round(model_ms, 2),
        inputTokens=sum(c["inputTokens"] for c in all_calls),
        outputTokens=sum(c["outputTokens"] for c in all_calls),
        unsafeClicks=sum(not (a["inLight"] and a["legal"]) for a in data["actions"]),
        rankPenalty=sum(
            a["preferenceRank"]
            for a in data["actions"]
            if a["preferenceRank"] is not None
        ),
        unchangedWhilePending=sum(a["pendingRepair"] for a in data["actions"]),
    )
    return data


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cases", type=int, default=8, choices=range(1, 9))
    p.add_argument("--name", default="dynamic-results.json")
    p.add_argument("--compiler", choices=["v1", "v2"], default="v2")
    a = p.parse_args()
    st = planner.local_model()
    print("model", Path(st["path"]).name, "load ms", st["loadMs"], flush=True)
    results = []
    for i in range(a.cases):
        contract, initial = compile_goal(TASKS[i]["goal"], a.compiler)
        print(
            "COMPILE",
            i,
            contract,
            "match",
            contract == TASKS[i]["expected"],
            flush=True,
        )
        order = STRATEGIES[i % 4 :] + STRATEGIES[: i % 4]
        for mode in order:
            row = episode(i, mode, contract, initial)
            results.append(row)
            info = dict(
                compilerVersion=a.compiler,
                model=Path(st["path"]).name,
                device=st["device"],
                loadMs=st["loadMs"],
                clock="Initial compile shared once per case and charged to each strategy. Active scene time advances by measured asynchronous repair latency, excluding host render/vision time; not a live wall-clock UI trial.",
                results=results,
            )
            (ROOT / "proof" / a.name).write_text(
                json.dumps(info, ensure_ascii=False, indent=2), encoding="utf8"
            )
            print(
                {
                    k: row.get(k)
                    for k in (
                        "task",
                        "mode",
                        "success",
                        "sceneSec",
                        "modelCalls",
                        "correct",
                        "unsafeClicks",
                        "discarded",
                        "contractMatches",
                    )
                },
                flush=True,
            )


if __name__ == "__main__":
    main()
