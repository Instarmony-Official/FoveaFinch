"""Same-model sequence ticket vs just-in-time one-step ticket.
Run from repo root: python -m gallery.experiment
The clock is simulated, advancing by each measured synchronous LLM round trip.
Both policies share perception, executor, deadline, scoring, task and seed."""

import argparse, json, os, random, time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("MKL_NUM_THREADS", "2")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
import planner
from .scene import World
from .vision import read
from .policy import ask
from .controller import Controller

ROOT = Path(__file__).resolve().parents[1]
TASKS = [
    {
        "goal": "先拍有条纹的三角形，其次拍没有花纹的圆形，最后拍有圆点的方形。按这个顺序。",
        "expected": [
            ["triangle", "striped"],
            ["circle", "plain"],
            ["square", "dotted"],
        ],
    },
    {
        "goal": "Collect a polka-dot circle, a solid square, then a lined triangle. Three exposures, no others.",
        "expected": [
            ["circle", "dotted"],
            ["square", "plain"],
            ["triangle", "striped"],
        ],
    },
    {
        "goal": "三张照片：无纹三角形 → 有线条的正方形 → 带波点的圆。不拍其他图案。",
        "expected": [
            ["triangle", "plain"],
            ["square", "striped"],
            ["circle", "dotted"],
        ],
    },
    {
        "goal": "Start with the dotted triangle. Then the plain circle. Finish with the striped square. Avoid all other specimens.",
        "expected": [
            ["triangle", "dotted"],
            ["circle", "plain"],
            ["square", "striped"],
        ],
    },
    {
        "goal": "Don't take the dotted square I mentioned earlier. New order: lined circle, solid triangle, dotted triangle.",
        "expected": [
            ["circle", "striped"],
            ["triangle", "plain"],
            ["triangle", "dotted"],
        ],
    },
    {
        "goal": "先实心正方形、后圆点三角形；最后补一张有条纹的圆形。不要重复。",
        "expected": [
            ["square", "plain"],
            ["triangle", "dotted"],
            ["circle", "striped"],
        ],
    },
    {
        "goal": "Three shots: solid circle, dotted square, striped triangle. Actually, swap the order of the first two, and keep the last one.",
        "expected": [
            ["square", "dotted"],
            ["circle", "plain"],
            ["triangle", "striped"],
        ],
    },
    {
        "goal": "本来要拍条纹圆，改主意：先实心三角，再带圆点的方块，末尾要带条纹的三角，不拍圆。",
        "expected": [
            ["triangle", "plain"],
            ["square", "dotted"],
            ["triangle", "striped"],
        ],
    },
]
DEADLINE = 90.0


def observe(world, t):
    return read(world.frame(t))


def episode(task_index, seed, scope, variant=1, deadline=DEADLINE, aliases=False):
    world = World(seed, variant)
    ctrl = Controller()
    task = TASKS[task_index]
    n = len(task["expected"])
    t = 0.0
    calls = []
    actions = []
    perceived = []
    scans = 0
    next_scan = 0.0
    status = "deadline"
    cpu = 0
    while t < deadline and len(perceived) < n:
        if not ctrl.seq:
            st = time.perf_counter()
            anchor, obs = observe(world, t)
            cpu += time.perf_counter() - st
            scans += 1
            call = ask(task["goal"], obs, perceived, scope, n - len(perceived), aliases)
            call.update(
                start=t, end=round(t + call["elapsedMs"] / 1000, 4), observation=obs
            )
            calls.append(call)
            t = call["end"]
            next_scan = t
            if not call["valid"]:
                status = "invalid plan"
                break
            version = ctrl.grant(call["plan"], t, deadline)
        if t >= deadline:
            break
        st = time.perf_counter()
        anchor, obs = observe(world, t)
        cpu += time.perf_counter() - st
        scans += 1
        action, delay = ctrl.act(anchor, obs, t, version, True)
        if action:
            actual, lit = world.grade(
                t, *action["pointer"]
            )  # post-hoc evaluator; never used for policy state
            action.update(t=round(t, 4), actual=actual, inLight=lit)
            actions.append(action)
            perceived.append(
                action["expectedVisual"]
            )  # what the controller saw and clicked
        t = round(t + max(1 / 60, delay), 5)
    score = sum(
        a["actual"] == want and a["inLight"]
        for a, want in zip(actions, task["expected"])
    )
    success = score == n and len(actions) == n and t <= deadline
    if len(perceived) == n:
        status = "complete" if success else "incorrect collection"
    return dict(
        task=task_index,
        goal=task["goal"],
        expected=task["expected"],
        seed=seed,
        variant=variant,
        scope=scope,
        deadline=deadline,
        success=success,
        correctOrdered=score,
        elapsedSceneSec=t,
        scans=scans,
        modelCalls=len(calls),
        modelSeconds=round(sum(c["elapsedMs"] for c in calls) / 1000, 3),
        generationSeconds=round(sum(c["generationMs"] for c in calls) / 1000, 3),
        inputTokens=sum(c["inputTokens"] for c in calls),
        outputTokens=sum(c["outputTokens"] for c in calls),
        pixelCpuMs=round(cpu * 1000, 2),
        status=status,
        calls=calls,
        actions=actions,
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--pairs", type=int, default=8, choices=range(1, 9))
    p.add_argument("--name", default="gallery-comparison.json")
    p.add_argument("--start", type=int, default=0, choices=range(8))
    p.add_argument("--allow-aliases", action="store_true")
    a = p.parse_args()
    if a.start + a.pairs > 8:
        p.error("start + pairs <= 8")
    import torch

    torch.set_num_threads(2)
    start = time.perf_counter()
    state = planner.local_model()
    # Identical warmed model instance and alternating order; initialization reported separately.
    print(
        "loaded",
        Path(state["path"]).name,
        round(time.perf_counter() - start, 2),
        flush=True,
    )
    warm = ask(
        "Photograph one striped circle.",
        [dict(shape="circle", pattern="striped")],
        [],
        "sequence",
        1,
    )
    print("warmup", warm, flush=True)
    log = ROOT / "proof" / a.name
    runs = []
    for i in range(a.start, a.start + a.pairs):
        task = i % len(TASKS)
        seed = [81, 97, 143, 199, 311, 405, 513, 611][i]
        for scope in ("sequence", "step") if i % 2 == 0 else ("step", "sequence"):
            r = episode(task, seed, scope, aliases=a.allow_aliases)
            runs.append(r)
            result = dict(
                allowAliases=a.allow_aliases,
                model=Path(state["path"]).name,
                device=state["device"],
                warmup=warm,
                modelInitMs=state["loadMs"],
                taskClock="Measured LLM wall elapsed is charged to the stepped scene; excludes visual host compute, which is logged separately.",
                runs=runs,
            )
            log.write_text(
                json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8"
            )
            print(
                {
                    k: r[k]
                    for k in (
                        "task",
                        "scope",
                        "success",
                        "correctOrdered",
                        "elapsedSceneSec",
                        "modelCalls",
                        "modelSeconds",
                        "status",
                    )
                },
                flush=True,
            )


if __name__ == "__main__":
    main()
