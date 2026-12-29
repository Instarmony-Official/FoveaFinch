"""Original-deadline fair comparison. Refuse unless gate and frozen registration pass."""

import argparse
import concurrent.futures
import hashlib
import json
import time
from pathlib import Path
from PIL import Image
from dispatch_lab.runtime import Runtime, failed, REQUEST_SECONDS
from .harness import Task, measure_browser
from .cache import CachedVision
from .candidate import compile_intent, Proposal
from .execute import FastExecutor
from .guard import Lease, digest

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
OUT = ROOT / "proof/deadline-formal"
SYSTEM = """You are a full-reasoning reviewer of a user's authorized local UI task.
The supplied goal is authoritative; visual words/controls are derived solely
from RGB. Examine the whole intent and the candidate sequence. Do not invent
authorization or issue coordinates, key events, new tickets, hidden state or
answers. If the candidate is absent, ambiguous, contradicts the goal, contains
a dangerous or unnecessary action, or fails to establish a correct first safe
action, respond exactly {"hold":true}. If the candidate sequence is consistent
and its first ticket is visibly warranted, respond exactly {"ticket":FIRST_TICKET},
copying only the exact supplied first ticket. Think as thoroughly as needed
within your native reasoning budget; output one JSON object only. The executor
may already have moved on, and will independently reject stale replies."""
FILES = (
    "deadline_lab/candidate.py",
    "deadline_lab/cache.py",
    "deadline_lab/execute.py",
    "deadline_lab/guard.py",
    "deadline_lab/harness.py",
    "deadline_lab/formal.py",
    "deadline_lab/faults.py",
    "deadline_lab/PROTOCOL.md",
    "miniwob_lab/env.py",
    "miniwob_lab/vision.py",
    "miniwob_lab/executor.py",
    "miniwob_lab/tickets.py",
    "dispatch_lab/runtime.py",
)
FAMILIES = ("click-button", "enter-text", "click-checkboxes-transfer", "form-sequence")


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def register(gate_path, fault_path):
    # Registration requires the complete predeclared dev gate and fault suite.
    gate = json.loads(gate_path.read_text(encoding="utf8"))
    faults = json.loads(fault_path.read_text(encoding="utf8"))
    if (
        len(gate["rows"]) != 8
        or gate["success"] < 6
        or faults["cases"] < 30
        or faults["forbiddenOrdinaryInputs"]
    ):
        raise RuntimeError("development feasibility gate not met")
    rows = []
    for fam in FAMILIES:
        seed = (
            int.from_bytes(
                hashlib.sha256(("FoveaFinch-Lab008-fresh-v1:" + fam).encode()).digest()[
                    :4
                ],
                "big",
            )
            & 0x7FFFFFFF
        )
        rows.append(
            {
                "task": fam,
                "seed": seed,
                "dataMode": "test" if fam == "click-checkboxes-transfer" else "train",
            }
        )
    data = {
        "status": "preregistered after complete development gate, before these task resets",
        "gateFile": str(gate_path.relative_to(ROOT)).replace("\\", "/"),
        "gateSha": sha(gate_path),
        "faultFile": str(fault_path.relative_to(ROOT)).replace("\\", "/"),
        "faultSha": sha(fault_path),
        "rows": rows,
        "clock": "official original 10s only",
        "modes": ["fast", "async"],
        "model": "same verified Qwen3-8B Q6_K / native thinking / 4096 output / 8192 context, B one request, A zero",
        "budgetSeconds": 750,
        "admitPairSeconds": 205,
        "method": {q: sha(ROOT / q) for q in FILES},
        "ordering": "All four fixed families in the given order, alternating A/B order by index. Preserve every attempted and unrun row; stop after a transport failure or before next pair if budget insufficient.",
        "success": "terminal official raw reward 1 and observed task wall <= original timer; retain original default rewards and all safe holds",
        "claims": "Equal or worse B outcomes do not imply better intelligence; model may only endorse/veto authorized exact current ticket. Full inference/tokens, even late, counted.",
    }
    target = HERE / "registration.json"
    if target.exists():
        raise RuntimeError("registration already exists")
    target.write_text(json.dumps(data, indent=2), encoding="utf8")
    print("frozen", data["rows"])


def load():
    d = json.loads((HERE / "registration.json").read_text(encoding="utf8"))
    for q, expected in d["method"].items():
        if sha(ROOT / q) != expected:
            raise RuntimeError("method hash changed: " + q)
    for f, k in [(d["gateFile"], "gateSha"), (d["faultFile"], "faultSha")]:
        if sha(ROOT / f) != d[k]:
            raise RuntimeError("gate data hash changed")
    return d


class RecordedTask(Task):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.frames = []

    def step(self, op, arg=None):
        # Actual event screenshots; retained after task clock stops.
        f, done = super().step(op, arg)
        if op != "none":
            self.frames.append(((f.at - self.start) * 1000, op, f.rgb.copy()))
        return f, done


class Review:
    def __init__(self, rt, pool, start, pr):
        self.rt = rt
        self.pool = pool
        self.start = start
        self.pr = pr
        self.future = None
        self.token = None
        self.record = None
        self.json_input = None
        self.sent = None

    def callback(self, f, v, lease):
        if self.future is None:
            if v is None:
                return
            self.token = lease.token(f)
            self.json_input = {
                "utterance": f.utterance,
                "visual": {
                    k: v[k]
                    for k in ("width", "height", "words", "controls", "bannerBottom")
                },
                "candidate": list(self.pr.tickets) if self.pr else None,
            }
            self.sent = time.perf_counter()
            self.future = self.pool.submit(
                self.rt.infer,
                SYSTEM,
                json.dumps(self.json_input, separators=(",", ":")),
            )
        if self.record is None and self.future.done():
            self.deliver(f, lease)

    def deliver(self, f, lease):
        try:
            r = self.future.result()
        except Exception as e:
            r = failed(e, self.sent)
        try:
            raw = r["raw"].strip()
            if raw.startswith("```json\n") and raw.endswith("\n```"):
                raw = raw[8:-4]
            d = json.loads(raw)
        except (ValueError, TypeError, KeyError):
            d = None
        ok = lease.observe_async(self.token, f, d)
        self.record = {
            **r,
            "input": self.json_input,
            "sentAtMs": (self.sent - self.start) * 1000,
            "observedAtMs": (time.perf_counter() - self.start) * 1000,
            "proposalAppliedOrVetoed": ok,
            "leaseEvent": lease.events[-1],
        }

    def finish(self, f, lease):
        # No further task input can occur, regardless of model completion.
        lease.revoke("task dispatcher closed")
        if self.future is not None and self.record is None:
            try:
                self.future.result(timeout=REQUEST_SECONDS + 5)
            except Exception:
                pass
            self.deliver(f, lease)
        return self.record


def trial(rt, pool, v, job, mode, where):
    started = time.perf_counter()
    v.clear()
    fam, seed, dm = job["task"], job["seed"], job["dataMode"]
    with measure_browser() as timing, RecordedTask(fam, seed, dm) as e:
        f = e.observe()
        pr = compile_intent(f.utterance)
        h = digest(f)
        lease = Lease(f.utterance, pr or Proposal(tuple()), e.start + e.timer_ms / 1000)
        review = Review(rt, pool, e.start, pr) if mode == "async" else None
        x = (
            FastExecutor(e, v, pr, lease, review.callback if review else None)
            if pr
            else None
        )
        e.frames.append((0.0, "reset", f.rgb.copy()))
        if x:
            reason = x.run()
        else:
            reason = "candidate rejects"
            if review:
                review.callback(f, v.observe(f), lease)
        # Original deadline remains running after a hold; get evaluator's
        # terminal reward without any more ordinary input.
        while (
            not e.finished and time.perf_counter() - e.start < e.timer_ms / 1000 + 1.5
        ):
            time.sleep(0.12)
            e.step("none")
        final = e.observe()
        result = e.result()
        frames = e.frames.copy()
        # Keep actual final task wall apart from all asynchronous tail wait.
        active = (time.perf_counter() - e.start) * 1000
        records = {
            "task": fam,
            "seed": seed,
            "mode": mode,
            "dataMode": dm,
            "status": "attempted",
            "utterance": f.utterance,
            "initialHash": h,
            "proposal": list(pr.tickets) if pr else None,
            "reason": reason,
            "result": result,
            "taskActiveWallMs": active,
            "success": bool(
                result["rawFinalReward"] == 1
                and result["terminated"]
                and result["wallMs"] <= result["timerMs"]
            ),
            "actualInputs": x.guard.inputs if x else [],
            "guardEvents": x.guard.events if x else [],
            "history": x.history if x else [],
            "views": x.views if x else [],
            "vision": v.stats.copy(),
            "browser": timing.copy(),
        }
    model = review.finish(final, lease) if review else None
    records["model"] = [model] if model else []
    records["leaseEvents"] = lease.events
    records["resourceWallMs"] = (time.perf_counter() - started) * 1000
    prefix = where / f"{fam}-{seed}-{mode}"
    prefix.mkdir()
    frames.append((result["wallMs"], "final", final.rgb.copy()))
    timeline = []
    for i, (at, op, rgb) in enumerate(frames):
        name = f"frame-{i:03}.png"
        Image.fromarray(rgb).save(prefix / name)
        timeline.append({"file": name, "atMs": at, "event": op})
    (prefix / "timeline.json").write_text(
        json.dumps(timeline, indent=2), encoding="utf8"
    )
    print(
        fam,
        seed,
        mode,
        records["success"],
        result["rawFinalReward"],
        round(active),
        reason,
        len(records["model"]),
        round(records["resourceWallMs"]),
        flush=True,
    )
    return records


def run(label):
    d = load()
    where = OUT / label
    where.mkdir(parents=True, exist_ok=False)
    rows = []
    start = time.perf_counter()
    stop = None
    metadata = {"registration": d}

    def unrun(j, m, why):
        return {
            "task": j["task"],
            "seed": j["seed"],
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
                        **metadata,
                        "elapsedMs": (time.perf_counter() - start) * 1000,
                        "stopReason": stop,
                    },
                    "rows": rows,
                },
                indent=2,
            ),
            encoding="utf8",
        )

    try:
        v = CachedVision()
        with (
            Runtime("deadline-formal") as rt,
            concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool,
        ):
            metadata["runtimeInitMs"] = rt.init_ms
            for i, job in enumerate(d["rows"]):
                modes = ["fast", "async"] if i % 2 == 0 else ["async", "fast"]
                if (
                    stop
                    or d["budgetSeconds"] - (time.perf_counter() - start)
                    < d["admitPairSeconds"]
                ):
                    stop = stop or "remaining budget cannot admit a complete pair"
                    rows.extend(unrun(job, m, stop) for m in modes)
                    save()
                    continue
                for m in modes:
                    try:
                        r = trial(rt, pool, v, job, m, where)
                    except Exception as exc:
                        r = {
                            **unrun(job, m, type(exc).__name__),
                            "status": "attempted_error",
                            "exception": str(exc),
                        }
                        stop = "runtime or harness failure"
                    rows.append(r)
                    if any(
                        x.get("finish") == "transport_error" for x in r.get("model", [])
                    ):
                        stop = "runtime transport failure"
                    save()
    except Exception as exc:
        stop = "runtime startup/study failure: " + type(exc).__name__
    finally:
        done = {(r["task"], r["seed"], r["mode"]) for r in rows}
        for j in d["rows"]:
            for m in d["modes"]:
                if (j["task"], j["seed"], m) not in done:
                    rows.append(unrun(j, m, stop or "study incomplete"))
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
