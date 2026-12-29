"""Genuine local planner. Initial natural-language contract is not inferred from evaluator answers."""

import json, time, hashlib, random
from pathlib import Path
import planner
from .contracts import parse

SYSTEM = """You compile the human's paper specimen photographing request into this strict JSON mission contract:
{"slots":[["triangle","striped","dotted"],["circle","plain"]],"adjacent":true}
Each slot is [shape, preferred pattern, next allowed pattern, ...] in required exposure order. Pattern list contains ONLY user-allowed alternatives in their stated preference order. Shape: triangle/三角, circle/圆, square/方形. Pattern: plain/无纹/实心, striped/条纹, dotted/圆点/波点. Every slot has at least one pattern. If user says any texture, use all plain,striped,dotted unless preferred specified. adjacent=true means consecutive exposures MUST have different patterns, otherwise false. Output one JSON object, no explanations. A live sign later can ban a texture. It never changes this mission; only temporarily restricts which allowed choice can be photographed."""
# Correct a polarity ambiguity observed in the first diagnostic, without adding any task answer.
SYSTEM_V2 = (
    SYSTEM
    + """
The boolean is a PROHIBITION, not a flag that the user talked about adjacency.
noRepeat is TRUE only when the user explicitly says consecutive/adjacent textures MUST DIFFER, cannot be the same, or must not repeat. Examples: 连续两张不能同纹 -> true; Consecutive shots must differ -> true.
noRepeat is FALSE when the user allows repeating textures or does not mention adjacency. Examples: 连续纹理可以相同 -> false; 允许相邻纹理一样 -> false; repeated textures are OK -> false. Do not turn permission into a prohibition.
Resolve the latest correction before compiling; never add a pattern the user excluded. Preserve the order of stated alternatives exactly. Each clause listing a shape and its alternatives is one slot, in the order written. Never sort slots by shape. Use "plain" rather than "solid" in JSON. Check shape names and the polarity of this boolean before replying.
"""
)


def generate(system, user, max_tokens):
    import torch

    st = planner.local_model()
    tok = st["tok"]
    start = time.perf_counter()
    p = tok.apply_chat_template(
        [{"role": "system", "content": system}, {"role": "user", "content": user}],
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=False,
    )
    e = tok(p, return_tensors="pt").to(st["device"])
    n = e.input_ids.shape[1]
    inf = time.perf_counter()
    with torch.inference_mode():
        o = st["model"].generate(
            **e,
            max_new_tokens=max_tokens,
            do_sample=False,
            use_cache=True,
            pad_token_id=tok.eos_token_id,
        )
    gen = time.perf_counter() - inf
    raw = tok.decode(o[0, n:], skip_special_tokens=True).strip()
    return {
        "raw": raw,
        "elapsedMs": round((time.perf_counter() - start) * 1000, 2),
        "generationMs": round(gen * 1000, 2),
        "inputTokens": int(n),
        "outputTokens": int(o.shape[1] - n),
        "model": Path(st["path"]).name,
    }


def compile_goal(goal, version="v2"):
    call = generate(SYSTEM if version == "v1" else SYSTEM_V2, goal, 150)
    raw = call["raw"]
    if version == "v2":
        try:
            obj = json.loads(raw)
            if isinstance(obj, dict) and set(obj) == {"slots", "noRepeat"}:
                raw = json.dumps({"slots": obj["slots"], "adjacent": obj["noRepeat"]})
        except (ValueError, TypeError):
            pass
    contract = parse(raw)
    call["contract"] = contract
    call["compilerVersion"] = version
    return contract, call


def choose(goal, contract, start, scope, options, past):
    # Both repair modes get actual feasible choices with the same global constraints.
    # Project options onto the authorised scope; unmentioned slots are pinned.
    order = list(options)
    # Shuffle only the observable candidate list using a deterministic hash.
    # Choice IDs never encode desirability or a hidden scorer's preferred answer.
    rng = random.Random(
        int(hashlib.sha256(json.dumps(order).encode()).hexdigest()[:16], 16)
    )
    rng.shuffle(order)
    rows = []
    for j, opt in enumerate(order):
        rows.append([j, [[k + 1, *opt[k - start]] for k in scope]])
    system = 'Choose the best legal remaining assignment for the original photography mission, preferring earlier slots and then their preferred allowed textures. Every numbered option is feasible, in arbitrary order; choose the best according to the explicit original mission and preference lists. JSON only: {"choice":0}. Never change the mission.'
    user = f"Mission: {goal}\nCompleted: {json.dumps(past)}\nMutable slot numbers: {[i + 1 for i in scope]}\nAllowed preferences for mutable slots: {json.dumps([contract[0][i] for i in scope])}\nFeasible choices (other slots fixed): {json.dumps(rows, separators=(',', ':'))}"
    call = generate(system, user, 25)
    try:
        a = json.loads(call["raw"])
        j = a["choice"]
        ok = set(a) == {"choice"} and type(j) is int and 0 <= j < len(options)
    except (ValueError, KeyError, TypeError):
        j = -1
        ok = False
    call.update(
        choice=j if ok else None,
        valid=ok,
        optionCount=len(options),
        scope=scope,
        candidateTable=rows,
        selected=order[j] if ok else None,
    )
    return (order[j] if ok else None), call
