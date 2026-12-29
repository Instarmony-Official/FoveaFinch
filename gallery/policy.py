"""One and the same LLM, with two scopes. No task-specific scripted model answers."""

import json, time
import planner

SHAPES = ("circle", "triangle", "square")
PATTERNS = ("plain", "striped", "dotted")
SYSTEM = """Paper specimen photographer. Compile the latest user request into JSON only: a list of ordered pairs [shape,pattern].
Allowed shape: circle (round/圆/圆形), triangle (三角), square (四方/方形).
Allowed pattern: plain (solid/实心/无纹), striped (lines/条纹), dotted (dots/圆点/波点).
An example output is [["square","striped"],["circle","dotted"]]. Apply the requested order, not positions in the image. Exclude everything not requested. Do not add commentary. Empty list if the request is unsupported or complete. A visible inventory lists what can be selected, not the intended order."""


def normalize(raw, scope, remaining, aliases=False):
    """Shared tolerant syntax; validates every pair. A step policy can execute only its first.
    A sequence may issue a shorter prefix, then replan; neither loses on benign nesting syntax."""
    try:
        ans = json.loads(raw)
        if (
            isinstance(ans, list)
            and len(ans) == 2
            and all(isinstance(a, str) for a in ans)
        ):
            ans = [ans]
        if aliases and isinstance(ans, list):
            # A shared harmless syntax recovery: known synonyms and reversed typed fields.
            # (The allowed shape and texture vocabularies never overlap.)
            shape_aliases = {"round": "circle"}
            pattern_aliases = {
                "solid": "plain",
                "lines": "striped",
                "lined": "striped",
                "dots": "dotted",
                "polka-dot": "dotted",
            }

            def canonical(pair):
                if (
                    not isinstance(pair, list)
                    or len(pair) != 2
                    or not all(isinstance(v, str) for v in pair)
                ):
                    return pair
                a, b = pair
                if (
                    shape_aliases.get(b, b) in SHAPES
                    and pattern_aliases.get(a, a) in PATTERNS
                ):
                    a, b = b, a
                return [shape_aliases.get(a, a), pattern_aliases.get(b, b)]

            ans = [canonical(a) for a in ans]
        valid = (
            isinstance(ans, list)
            and 1 <= len(ans) <= remaining
            and all(
                isinstance(a, list)
                and len(a) == 2
                and a[0] in SHAPES
                and a[1] in PATTERNS
                for a in ans
            )
        )
        if valid:
            return ans if scope == "sequence" else ans[:1], True
    except (TypeError, ValueError):
        pass
    return [], False


def ask(goal, inventory, already, scope, remaining, aliases=False):
    t = time.perf_counter()
    st = planner.local_model()
    tok = st["tok"]
    import torch

    seen = sorted({(s["shape"], s["pattern"]) for s in inventory})
    scope_text = (
        "Return ALL remaining ordered pairs."
        if scope == "sequence"
        else 'Return ONLY the SINGLE next unresolved pair as a one-element list, e.g. [["circle","plain"]].'
    )
    user = f"Latest request: {goal}\nVisible inventory (unordered): {json.dumps(seen)}\nAlready collected in order: {json.dumps(already)}\nNumber of specimens still requested: {remaining}. {scope_text}"
    p = tok.apply_chat_template(
        [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=False,
    )
    enc = tok(p, return_tensors="pt").to(st["device"])
    n = enc.input_ids.shape[1]
    inf = time.perf_counter()
    with torch.inference_mode():
        y = st["model"].generate(
            **enc,
            max_new_tokens=85,
            do_sample=False,
            use_cache=True,
            pad_token_id=tok.eos_token_id,
        )
    gen = time.perf_counter() - inf
    raw = tok.decode(y[0, n:], skip_special_tokens=True).strip()
    ans, valid = normalize(raw, scope, remaining, aliases)
    return {
        "plan": ans,
        "raw": raw,
        "valid": valid,
        "elapsedMs": round((time.perf_counter() - t) * 1000, 2),
        "generationMs": round(gen * 1000, 2),
        "inputTokens": int(n),
        "outputTokens": int(y.shape[1] - n),
    }
