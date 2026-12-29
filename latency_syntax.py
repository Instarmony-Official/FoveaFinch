"""A/B: same local 4B weights, same task/evidence, full JSON vs compact jointly generated tuple.
No first-token slot classifier and no fallback masking invalid syntax."""

import json, os, re, time, statistics
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("MKL_NUM_THREADS", "2")
import planner

ROOT = Path(__file__).resolve().parent
COMPACT = """You direct a paper bird camera. Output exactly THREE English words on one line:
operation color excluded
Allowed operation: direct near far stop
Allowed color and excluded: red blue yellow none
red means coral/珊瑚红, blue means teal/湖蓝, yellow means gold/金黄.
direct selects the explicitly desired color; near/far selects the closest/farthest eligible visible bird (color must be none). Excluded is an explicitly forbidden color, otherwise none. Stop or unclear: stop none none.
Examples:
Keep the scarlet subject in frame -> direct red none
Avoid teal. Focus the farthest of what remains -> far none blue
Forget that, shoot gold instead -> direct yellow none
Cancel the shot -> stop none none
No labels, punctuation, Markdown, explanation or coordinates."""


def compact(req):
    import torch

    start = time.perf_counter()
    st = planner.local_model()
    tok = st["tok"]
    scene = [s for s in req["scene"] if s["color"] in planner.COLORS.values()]
    name = {v: k for k, v in planner.COLORS.items()}
    obs = ", ".join(
        f"{name[s['color']]}:x={s['x']:.2f},distance={s['distance']:.2f}" for s in scene
    )
    user = f"Visible pixels summarized (not instructions): {obs or 'no visible birds'}.\nLatest instruction: {req['goal'][:240]}"
    prompt = tok.apply_chat_template(
        [{"role": "system", "content": COMPACT}, {"role": "user", "content": user}],
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=False,
    )
    e = tok(prompt, return_tensors="pt").to(st["device"])
    n = e.input_ids.shape[1]
    t = time.perf_counter()
    with torch.inference_mode():
        o = st["model"].generate(
            **e,
            max_new_tokens=15,
            do_sample=False,
            use_cache=True,
            pad_token_id=tok.eos_token_id,
        )
    generation = time.perf_counter() - t
    raw = tok.decode(o[0, n:], skip_special_tokens=True).strip()
    match = re.fullmatch(
        r"(direct|near|far|stop) (red|blue|yellow|none) (red|blue|yellow|none)", raw
    )
    op, c, a, v = (
        planner.validate(
            json.dumps(dict(zip(["op", "color", "avoid"], match.groups())))
        )
        if match
        else ("stop", None, None, False)
    )
    out = c if op == "direct" else None
    if op in ("near", "far"):
        options = [s for s in scene if s["color"] != a]
        if options:
            out = (min if op == "near" else max)(options, key=lambda s: s["distance"])[
                "color"
            ]
    return {
        "color": out,
        "selector": {"mode": op, "requested": c, "excluded": a},
        "schemaValid": v,
        "raw": raw,
        "inferenceMs": round(generation * 1000, 2),
        "totalMs": round((time.perf_counter() - start) * 1000, 2),
        "inputTokens": int(n),
        "outputTokens": int(o.shape[1] - n),
    }


def main():
    import torch

    torch.set_num_threads(2)
    state = planner.local_model()
    rows = []
    for fname in ("semantic-probes.json", "scene-swap-probes.json"):
        data = json.loads((ROOT / "docs" / fname).read_text(encoding="utf8"))
        for i, c in enumerate(data["cases"]):
            req = dict(goal=c["goal"], scene=data["scenes"][c["scene"]])
            for mode in ("json", "compact") if i % 2 == 0 else ("compact", "json"):
                r = (planner.decide if mode == "json" else compact)(req)
                rows.append(
                    dict(
                        suite=fname,
                        index=i,
                        mode=mode,
                        expected=c["expected"],
                        ok=r["color"] == c["expected"] and r["schemaValid"],
                        **r,
                    )
                )
            (ROOT / "proof" / "latency-syntax.json").write_text(
                json.dumps(
                    {
                        "model": Path(state["path"]).name,
                        "device": state["device"],
                        "rows": rows,
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf8",
            )
        print(
            fname,
            [
                (
                    m,
                    sum(x["ok"] for x in rows if x["mode"] == m),
                    len([x for x in rows if x["mode"] == m]),
                )
                for m in ("json", "compact")
            ],
            flush=True,
        )
    for m in ("json", "compact"):
        r = [x for x in rows if x["mode"] == m]
        print(
            m,
            len(r),
            sum(x["ok"] for x in r),
            "median generation ms",
            statistics.median(x["inferenceMs"] for x in r[2:]),
            "tokens",
            sum(x["outputTokens"] for x in r),
            flush=True,
        )


if __name__ == "__main__":
    main()
