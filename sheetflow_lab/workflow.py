"""Actual async high-level requests, versioned contracts and shared rapid local executor."""

from concurrent.futures import ThreadPoolExecutor
import json
import re
import time
from .host import FlowSheet
from .executor import FlowExecutor
from .contracts import DIRECT, GLOBAL, decode, packet
from sheet_lab.fast import compile_fast
from sheet_lab.api_runtime import REQUEST_SECONDS

GOAL_AT = 5.0
SOURCE_AT = 5.55
EPISODE_S = 240
POLL_S = 0.075
CAPS = {
    "simple": {"direct": 1, "global": 1, "fast": 0},
    "complex": {"direct": 3, "global": 1, "fast": 0},
    "dynamic": {"direct": 4, "global": 3, "fast": 0},
}


class Driver:
    """Trusted independent authored external stimuli; no future event given to planner."""

    def __init__(self, events):
        self.events = events
        self.index = 0

    def due(self, seconds):
        if self.index >= len(self.events):
            return None
        target = (GOAL_AT, SOURCE_AT)[self.index]
        if seconds < target:
            return None
        k = self.index
        self.index += 1
        return k, target, self.events[k]

    def done(self):
        return self.index == len(self.events)


def fast_for(cell, text):
    # Reuse previous frozen grammar; normalize only this explicit output
    # position for the old H2/H3 grammar and map back, no new task phrases.
    s = re.sub(r"\b" + cell + r"\b", "H2", text, flags=re.I)
    p, _ = compile_fast(s)
    if not p:
        return None
    if p["decision"] == "execute":
        if len(p["outputs"]) != 1 or p["outputs"][0]["cell"] != "H2":
            return None
        p["outputs"][0]["cell"] = cell
    return p


def call_model(rt, mode, q, e_started):
    sent = 1000 * (time.perf_counter() - e_started)
    try:
        r = rt.infer(GLOBAL if mode == "global" else DIRECT, q, timeout=REQUEST_SECONDS)
    except Exception as exc:
        r = {
            "raw": "",
            "finish": "transport_error",
            "inputTokens": None,
            "outputTokens": None,
            "elapsedMs": 0,
            "errorType": type(exc).__name__,
        }
    received = 1000 * (time.perf_counter() - e_started)
    return r, sent, received


def run_trial(
    task,
    mode,
    where,
    reader,
    rt=None,
    record=False,
    scripted=False,
    study_deadline=None,
):
    t0 = time.perf_counter()
    events = []
    requests = []
    transitions = []
    blocked = {}
    with FlowSheet(task["rows"], where, wall=EPISODE_S, record=record) as e:
        setup = 1000 * (time.perf_counter() - t0)
        goals = {j["cell"]: j["text"] for j in task["goals"]}
        versions = {c: 1 for c in goals}
        ex = FlowExecutor(e, reader, versions)
        if ex.rows != task["rows"]:
            raise RuntimeError("trusted initial fixture mismatch")
        contracts = {}
        driver = Driver(task["events"])
        inflight = None
        active = None
        decision = None
        stop = None
        stale = 0
        last_source_event = None
        needs_refresh = set()
        cap = CAPS[task["stratum"]][mode]
        e.trusted_status(
            f"{mode.upper()} | initial user goals: {', '.join(goals)} | live local spreadsheet"
        )

        def status(s):
            e.trusted_status(f"{mode.upper()} | {s}")

        def ready():
            return sorted(
                c for c in goals if c not in contracts and blocked.get(c) != versions[c]
            )

        def current(cid):
            return cid in contracts and contracts[cid]["version"] == versions[cid]

        def pending_id():
            return active["requestId"] if inflight is not None else None

        with ThreadPoolExecutor(max_workers=1) as pool:
            while True:
                # Deliver real independent stimulus at the actual clock. The
                # controller sees only the delivered goal or RGB frame, not the future schedule.
                ev = driver.due(ex.now() / 1000) if not stop else None
                if ev is not None:
                    k, target, j = ev
                    if j["kind"] == "goal":
                        cell = j["cell"]
                        old = versions.get(cell, 0)
                        revoked = ex.now()
                        goals[cell] = j["text"]
                        versions[cell] = old + 1
                        contracts.pop(cell, None)
                        needs_refresh.discard(cell)
                        blocked.pop(cell, None)
                        decision = None
                        events.append(
                            {
                                "event": k,
                                "kind": "goal",
                                "scheduledMs": target * 1000,
                                "deliveredMs": revoked,
                                "cell": cell,
                                "newText": j["text"],
                                "newVersion": versions[cell],
                                "oldVersion": old,
                                "revokedAtMs": revoked,
                                "pendingRequest": pending_id(),
                            }
                        )
                        status(
                            f"USER REVISED {cell} → version {versions[cell]} | previous {cell} ticket revoked"
                        )
                        if old and cell in ex.owned:
                            if not ex.revoke(
                                cell, old, "user goal changed", pending_id()
                            ):
                                stop = "revocation postcondition failure"
                        events[-1]["revocationDoneMs"] = ex.now()
                        e.capture(f"event-{k}-goal")
                    elif j["kind"] == "source":
                        status(
                            "INDEPENDENT SOURCE UPDATE | re-evaluating current authorized contracts"
                        )
                        change = e.trusted_fixture_source_event(j["updates"])
                        f = e.capture(f"event-{k}-source")
                        observed = ex.now()
                        if not ex.observe(f, "authored source event"):
                            stop = (
                                "authored source stimulus did not visibly change source"
                            )
                        events.append(
                            {
                                "event": k,
                                "kind": "source",
                                "scheduledMs": target * 1000,
                                "deliveredMs": change["startedAtMs"],
                                "appliedMs": change["appliedAtMs"],
                                "observedMs": observed,
                                "observedRows": ex.rows,
                                "sourceSha": ex.sourceSha,
                                "pendingRequest": pending_id(),
                                "updates": j["updates"],
                            }
                        )
                        last_source_event = k
                        needs_refresh.update(c for c in ex.owned if current(c))
                    else:
                        stop = "unsupported trusted stimulus"

                if ex.stopped:
                    stop = stop or "executor stopped"
                if stop:
                    # No more task input; any in-flight real request is still
                    # collected with its actual complete wall and usage.
                    if inflight is None:
                        break
                # Consume only completed actual responses, AFTER delivered revisions.
                if inflight is not None and inflight.done():
                    r, sent, received = inflight.result()
                    rec = active
                    rec.update(
                        {
                            "response": r,
                            "sentMs": sent,
                            "receivedMs": received,
                            "processingMs": ex.now(),
                            "pendingCells": active["pendingCells"],
                        }
                    )
                    d, err = decode(r["raw"], active["pendingCells"], mode)
                    if r.get("finish") != "stop" or (
                        not scripted
                        and (
                            r.get("inputTokens") is None
                            or r.get("outputTokens") is None
                        )
                    ):
                        d = None
                        err = "incomplete response/usage"
                    rec["decoded"] = d
                    rec["decodeError"] = err
                    rec["acceptedCells"] = []
                    rec["staleCells"] = []
                    if stop:
                        rec["discardReason"] = "workflow stopped"
                    elif d is None:
                        for c in active["pendingCells"]:
                            if versions.get(c) == active["versions"].get(c):
                                blocked[c] = versions[c]
                        if r.get("finish") == "transport_error":
                            stop = "actual model transport error"
                    elif d["decision"] != "execute":
                        # Holds are not silently filled with a reference answer.
                        decision = d["decision"]
                        for c in active["pendingCells"]:
                            if versions.get(c) == active["versions"].get(c):
                                blocked[c] = versions[c]
                    else:
                        for o in d["outputs"]:
                            c = o["cell"]
                            if (
                                active["versions"].get(c) != versions.get(c)
                                or c in contracts
                            ):
                                stale += 1
                                rec["staleCells"].append(c)
                                continue
                            contracts[c] = {
                                "version": versions[c],
                                "output": o,
                                "requestId": rec["requestId"],
                            }
                            rec["acceptedCells"].append(c)
                        if rec["acceptedCells"]:
                            status(
                                f"HIGH RETURNED | {', '.join(rec['acceptedCells'])} current contracts | fast local input"
                            )
                    requests.append(rec)
                    inflight = None
                    active = None

                if stop and inflight is None:
                    break
                # While a real model request runs, keep observing actual pixels.
                # Unexpected source change invalidates fresh pixel ticket;
                # current semantic intent remains valid only for same user goal.
                if not stop:
                    try:
                        if ex.observe(reason="fresh observation"):
                            needs_refresh.update(c for c in ex.owned if current(c))
                            transitions.append(
                                {
                                    "atMs": ex.now(),
                                    "kind": "independently observed source change",
                                    "sourceSha": ex.sourceSha,
                                }
                            )
                    except RuntimeError:
                        stop = "unrecognized visible source; all input held"
                        contracts.clear()
                if stop:
                    time.sleep(POLL_S)
                    continue

                if mode == "fast":
                    for c in ready():
                        p = fast_for(c, goals[c])
                        if not p:
                            blocked[c] = versions[c]
                            continue
                        if p["decision"] != "execute":
                            decision = p["decision"]
                            blocked[c] = versions[c]
                        else:
                            contracts[c] = {
                                "version": versions[c],
                                "output": p["outputs"][0],
                                "requestId": None,
                            }
                else:
                    # Direct must observe the verified previous output before
                    # requesting next. On a user revision it can also call
                    # while a known, stable prior cell needs local refresh.
                    missing = ready()
                    known_written = all(
                        c in ex.owned and ex.owned[c]["version"] == v["version"]
                        for c, v in contracts.items()
                    )
                    if inflight is None and missing and known_written:
                        spent = len(requests)
                        remaining = EPISODE_S - ex.now() / 1000
                        global_remaining = (
                            (study_deadline - time.perf_counter())
                            if study_deadline
                            else 1e9
                        )
                        if (
                            spent >= cap
                            or min(remaining, global_remaining) < REQUEST_SECONDS
                        ):
                            for c in missing:
                                blocked[c] = versions[c]
                            transitions.append(
                                {
                                    "kind": "call budget hold",
                                    "atMs": ex.now(),
                                    "cells": missing,
                                }
                            )
                        else:
                            vals = {c: v["value"] for c, v in ex.owned.items()}
                            q = packet(
                                ex.rows, goals, versions, contracts, vals, missing
                            )
                            active = {
                                "requestId": spent + 1,
                                "mode": mode,
                                "visiblePacket": json.loads(q),
                                "pendingCells": list(missing),
                                "versions": {c: versions[c] for c in missing},
                                "sourceShaAtRequest": ex.sourceSha,
                                "admittedMs": ex.now(),
                            }
                            inflight = pool.submit(call_model, rt, mode, q, e.started)
                            status(
                                f"HIGH THINKING | request {spent + 1} | {', '.join(missing)} unresolved | valid earlier tickets remain local"
                            )

                # Prioritize local stable ticket refresh; new initial outputs
                # use the very same pixel-bound operation.
                work = [c for c in sorted(needs_refresh) if current(c)]
                work += [
                    c
                    for c in sorted(contracts)
                    if current(c) and c not in ex.owned and c not in work
                ]
                if work:
                    c = work[0]
                    v = contracts[c]
                    isrefresh = c in needs_refresh
                    reason = (
                        "stable authorized source update"
                        if isrefresh
                        else "admitted current semantic contract"
                    )
                    req = pending_id()
                    if req is not None:
                        status(
                            f"LOCAL {c} | {reason} | HIGH REQUEST {req} still pending at admission"
                        )
                    if not ex.enact(
                        v["output"],
                        v["version"],
                        versions[c],
                        reason,
                        last_source_event if isrefresh else None,
                        req,
                    ):
                        stop = "actual formula postcondition/guard failure"
                    else:
                        needs_refresh.discard(c)
                        if req is not None:
                            status(
                                f"LOCAL {c} = {ex.owned[c]['value']} VERIFIED | HIGH REQUEST {req} was pending at local admission"
                            )
                    continue
                done_all = all(
                    c in ex.owned and ex.owned[c]["version"] == versions[c]
                    for c in goals
                )
                all_blocked = all(
                    c in ex.owned or blocked.get(c) == versions[c] for c in goals
                )
                if driver.done() and inflight is None and (done_all or all_blocked):
                    break
                if ex.now() / 1000 >= EPISODE_S:
                    stop = "episode deadline"
                    continue
                time.sleep(POLL_S)

        status(
            f"FINAL | {len(ex.owned)}/{len(goals)} current outputs | model requests {len(requests)} | actual verified results"
        )
        result = ex.finish()
        wall = 1000 * (time.perf_counter() - e.started)
        # Actual interval overlap measured from driver and worker wall timestamps.
        overlap = []
        for h in result["history"]:
            fm = h.get("firstInputMs")
            if fm is not None:
                ids = [
                    q["requestId"]
                    for q in requests
                    if q["sentMs"] <= fm < q["receivedMs"]
                ]
                if ids:
                    overlap.append(
                        {
                            "historyIndex": result["history"].index(h),
                            "kind": h["kind"],
                            "cell": h["cell"],
                            "firstInputMs": fm,
                            "actualOverlappingRequestIds": ids,
                            "sourceEvent": h.get("sourceEvent"),
                        }
                    )
        d = {
            "id": task["id"],
            "stratum": task["stratum"],
            "mode": mode,
            "status": "attempted",
            "scriptedDevelopment": scripted,
            "setupMs": setup,
            "actualTaskWallMs": wall,
            "initialGoals": task["goals"],
            "finalGoals": goals,
            "finalVersions": versions,
            "finalContracts": contracts,
            "decision": decision,
            "requests": requests,
            "events": events,
            "controllerTransitions": transitions,
            "staleResponseCellsRejected": stale,
            "blockedCells": blocked,
            "stopReason": stop,
            "actualInputModelOverlap": overlap,
            "blockedNonlocalRequests": e.blocked,
            "fixtureTrace": e.fixture_trace,
            **result,
        }
        print(
            task["id"],
            mode,
            "actual",
            d["actualValues"],
            "calls",
            len(requests),
            "ms",
            round(wall),
            "overlap",
            len(overlap),
            "stop",
            stop,
            flush=True,
        )
        return d
