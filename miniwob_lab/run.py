"""Paired actual MiniWoB RGB-only evaluation. Official and relaxed conditions never pooled."""

import hashlib
import json
import time
from PIL import Image
from dispatch_lab.runtime import Runtime, failed, REQUEST_SECONDS
from .env import LocalTask, ROOT
from .executor import Executor
from .vision import Vision
from .tickets import decode
from .prompts import SPARSE, DIRECT
from .freeze import verify

OUT = ROOT / "proof/miniwob-run"


def save(name, obj):
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / name).write_text(
        json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf8"
    )


def image(frame, path):
    Image.fromarray(frame.rgb if hasattr(frame, "rgb") else frame).save(path)


def visible(view):
    return {
        k: view[k] for k in ("width", "height", "bannerBottom", "words", "controls")
    }


def model_message(task, view, history):
    # Only official natural-language instruction and RGB-derived screen symbols.
    return json.dumps(
        {
            "utterance": task.observe().utterance,
            "visual": visible(view),
            "history": history[-12:],
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )


def episode(rt, vision, job, mode, relaxed, deadline, record=False):
    key = f"{job['task']}-{job['seed']}-{mode}-" + (
        "relaxed" if relaxed else "official"
    )
    prefix = OUT / key
    model = []
    reason = ""
    transport_failed = False
    start = time.perf_counter()
    try:
        with LocalTask(job["task"], job["seed"], job["dataMode"], relaxed) as e:
            ex = Executor(e, vision)
            f0 = e.observe()
            image(f0, prefix.with_name(prefix.name + "-start.png"))
            initial_hash = hashlib.sha256(f0.rgb.tobytes()).hexdigest()
            if record:
                ex.screens.append((0.0, f0.rgb.copy(), "reset"))
            while not e.finished and len(model) < 6 and ex.primitives < 25:
                if deadline - time.monotonic() < REQUEST_SECONDS:
                    reason = "global budget cannot admit a full model request"
                    break
                # At most one current episode, poll the real timer before inference.
                if not ex.poll():
                    reason = "official terminal before request"
                    break
                f, v = ex.snapshot()
                prompt = model_message(e, v, ex.history)
                sent = time.perf_counter()
                try:
                    r = rt.infer(SPARSE if mode == "sparse" else DIRECT, prompt)
                except Exception as err:
                    r = failed(err, sent)
                    transport_failed = True
                model.append(
                    {
                        **r,
                        "input": json.loads(prompt),
                        "sentAtMs": round((sent - e.start) * 1000, 2),
                        "returnedAtMs": round(
                            (time.perf_counter() - e.start) * 1000, 2
                        ),
                    }
                )
                if transport_failed:
                    reason = "runtime transport failed"
                    break
                # Full native inference time is preserved even if the official timer expired.
                if not ex.poll():
                    reason = "episode terminal while model was thinking"
                    break
                tickets = decode(r["raw"], mode)
                if not tickets:
                    ex.history.append(
                        {
                            "ticket": None,
                            "ok": False,
                            "note": "invalid model output",
                            "primitiveCount": 0,
                            "elapsedMs": 0,
                        }
                    )
                    reason = "invalid ticket"
                    continue
                for t in tickets:
                    if e.finished:
                        break
                    ok, note = ex.execute(t)
                    if not ok:
                        reason = "local verifier held: " + note
                        break
                    reason = ""
                if e.finished:
                    break
                if time.monotonic() >= deadline:
                    reason = "global model budget reached"
                    break
            if not e.finished and not relaxed:
                # If stopped before default deadline, report actual final upstream timeout
                # rather than invent a reward; never execute any more user input.
                left = max(0, e.timer_ms / 1000 - (time.perf_counter() - e.start))
                if left <= 12 and time.monotonic() + left < deadline:
                    time.sleep(left + 0.15)
                    try:
                        ex.poll()
                    except RuntimeError:
                        pass
            result = e.result()
            if not reason and not e.finished:
                reason = "bounded episode stopped"
            image(e.observe(), prefix.with_name(prefix.name + "-final.png"))
            # Store original RGB frame per actual recorded step on the predetermined exemplar.
            frames = []
            if record:
                framefolder = OUT / (key + "-frames")
                framefolder.mkdir(exist_ok=True)
                for i, (ms, rgb, op) in enumerate(ex.screens):
                    name = f"frame-{i:03d}.png"
                    image(rgb, framefolder / name)
                    frames.append({"file": name, "atMs": ms, "event": op})
                save(key + "-frames.json", frames)
            return dict(
                task=job["task"],
                seed=job["seed"],
                mode=mode,
                condition="relaxed" if relaxed else "official",
                status="terminated" if e.finished else "held",
                reason=reason,
                rawSuccess=result["rawFinalReward"] is not None
                and result["rawFinalReward"] >= 0.999999,
                result=result,
                initialUtterance=f0.utterance,
                initialRgbSha256=initial_hash,
                model=model,
                history=ex.history,
                observations=ex.views,
                ocrMs=ex.ocr_ms,
                primitives=ex.primitives,
                noops=ex.noops,
                actualElapsedIncludingSetupMs=round(
                    (time.perf_counter() - start) * 1000, 2
                ),
                representativeFrames=frames,
                transportFailed=transport_failed,
            )
    except Exception as err:
        return dict(
            task=job["task"],
            seed=job["seed"],
            mode=mode,
            condition="relaxed" if relaxed else "official",
            status="harness_error",
            reason=type(err).__name__ + ": " + str(err)[:500],
            rawSuccess=False,
            model=model,
            history=[],
            observations=[],
            primitives=0,
            noops=0,
            ocrMs=0,
            actualElapsedIncludingSetupMs=round(
                (time.perf_counter() - start) * 1000, 2
            ),
            transportFailed=transport_failed,
        )


def unrun(job, mode, relaxed, why):
    return dict(
        task=job["task"],
        seed=job["seed"],
        mode=mode,
        condition="relaxed" if relaxed else "official",
        status="not_run",
        reason=why,
        rawSuccess=False,
        model=[],
        history=[],
        observations=[],
        primitives=0,
        noops=0,
        ocrMs=0,
    )


def main():
    verify()
    reg = json.loads(
        (ROOT / "miniwob_lab/registration.json").read_text(encoding="utf8")
    )
    cases = reg["rows"]
    start = time.monotonic()
    deadline = start + reg["wallBudgetSeconds"]
    vision = Vision()
    rows = []
    meta = {
        "registration": reg,
        "ocrInitMs": vision.init_ms,
        "modelMaxOutput": 4096,
        "screenshotOnly": True,
    }
    save("results.json", {"metadata": meta, "rows": rows})
    stopped = None
    try:
        with Runtime("miniwob-transfer") as rt:
            meta["runtimeInitMs"] = rt.init_ms
            warm = json.dumps(
                {
                    "utterance": "Click the visible button Sample.",
                    "visual": {
                        "width": 160,
                        "height": 210,
                        "bannerBottom": 50,
                        "words": [
                            {
                                "text": "Sample",
                                "box": [35, 80, 90, 95],
                                "center": [62, 87],
                                "confidence": 0.99,
                            }
                        ],
                        "controls": [
                            {
                                "kind": "button",
                                "box": [25, 74, 100, 104],
                                "center": [62, 89],
                                "insideText": ["Sample"],
                            }
                        ],
                    },
                    "history": [],
                }
            )
            try:
                meta["warmup"] = rt.infer(DIRECT, warm)
            except Exception as err:
                stopped = "runtime warmup failed: " + type(err).__name__
            for family in reg["orderedFamilies"]:
                group = [q for q in cases if q["task"] == family]
                for relaxed in (False, True):
                    for j, job in enumerate(group):
                        if not stopped and deadline - time.monotonic() < 330:
                            stopped = "remaining global wall budget cannot admit another full pair"
                        for mode in (
                            ("sparse", "direct") if j % 2 == 0 else ("direct", "sparse")
                        ):
                            if stopped:
                                r = unrun(job, mode, relaxed, stopped)
                            elif deadline - time.monotonic() < 165:
                                stopped = "global budget exhausted before full request"
                                r = unrun(job, mode, relaxed, stopped)
                            else:
                                r = episode(
                                    rt,
                                    vision,
                                    job,
                                    mode,
                                    relaxed,
                                    deadline,
                                    record=(
                                        relaxed
                                        and family == reg["primaryFamily"]
                                        and j == 0
                                    ),
                                )
                                if r.get("transportFailed"):
                                    stopped = "runtime transport failed; do not restart during frozen study"
                            rows.append(r)
                            meta["studyElapsedMs"] = round(
                                (time.monotonic() - start) * 1000, 2
                            )
                            save("results.json", {"metadata": meta, "rows": rows})
                            print(
                                job["task"],
                                job["seed"],
                                r["condition"],
                                mode,
                                r["status"],
                                r.get("result", {}).get("rawFinalReward"),
                                "calls",
                                len(r["model"]),
                                "wall",
                                r.get("actualElapsedIncludingSetupMs"),
                                flush=True,
                            )
    except Exception as err:
        stopped = "runtime startup or study failed: " + type(err).__name__
    finally:
        completed = {(r["task"], r["seed"], r["condition"], r["mode"]) for r in rows}
        for job in cases:
            for relaxed in (False, True):
                for mode in ("sparse", "direct"):
                    cond = "relaxed" if relaxed else "official"
                    if (job["task"], job["seed"], cond, mode) not in completed:
                        rows.append(
                            unrun(
                                job,
                                mode,
                                relaxed,
                                stopped or "bounded study incomplete",
                            )
                        )
        meta["studyElapsedMs"] = round((time.monotonic() - start) * 1000, 2)
        meta["stopReason"] = stopped
        save("results.json", {"metadata": meta, "rows": rows})


if __name__ == "__main__":
    main()
