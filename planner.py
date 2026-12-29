"""Local model compiles intent into validated JSON; exact geometry comes only from RGB perceptions."""

from pathlib import Path
import json
import os
import threading
import time

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
LOCK = threading.Lock()
STATE = {}
COLORS = {"red": "coral", "blue": "teal", "yellow": "gold"}
SYSTEM = """You are the director of a paper bird camera. Compile the user's NEW instruction into ONLY one JSON object with exactly these keys:
{"op":"direct|near|far|stop","color":"red|blue|yellow|none","avoid":"red|blue|yellow|none"}.
Use English enum literals. red=coral/珊瑚红, blue=teal/湖蓝/青蓝, yellow=gold/金黄.
direct means photograph one named color; set color to the desired color. near/far mean choose nearest/farthest to the light band from eligible visible birds; color must be none. avoid is a color explicitly forbidden by the user, never the desired color; set avoid=none if no exclusion. Stop or unclear means stop with color and avoid both none.
Examples:
Keep the scarlet subject in frame -> {"op":"direct","color":"red","avoid":"none"}
Avoid teal. Focus the farthest of what remains -> {"op":"far","color":"none","avoid":"blue"}
Forget that, shoot gold instead -> {"op":"direct","color":"yellow","avoid":"none"}
Cancel the shot -> {"op":"stop","color":"none","avoid":"none"}
No markdown, explanations, tools, code, coordinates or other fields."""


def modelpath():
    root = Path(__file__).resolve().parent / ".models"
    big = root / "Qwen3-4B-Instruct-2507"
    return os.getenv(
        "FOVEA_MODEL",
        str(
            big
            if all(
                (big / f"model-{i:05d}-of-00003.safetensors").is_file()
                for i in range(1, 4)
            )
            else root / "Qwen3-0.6B"
        ),
    )


def local_model():
    if STATE:
        return STATE
    import torch

    # Bound this dedicated local inference process rather than consuming every CPU core.
    threads = int(os.getenv("FOVEA_CPU_THREADS", "2"))
    if not 1 <= threads <= 16:
        raise ValueError("FOVEA_CPU_THREADS must be in [1,16]")
    torch.set_num_threads(threads)
    from transformers import AutoTokenizer, AutoModelForCausalLM

    start = time.perf_counter()
    path = modelpath()
    tok = AutoTokenizer.from_pretrained(
        path, local_files_only=True, trust_remote_code=False
    )
    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    dtype = (
        torch.bfloat16
        if device.startswith("cuda") and torch.cuda.is_bf16_supported()
        else (torch.float16 if device.startswith("cuda") else torch.float32)
    )
    load_mode = os.getenv("FOVEA_LOAD_MODE", "copy")
    if load_mode not in ("copy", "direct"):
        raise ValueError("FOVEA_LOAD_MODE must be copy or direct")
    mapping = (
        {"device_map": {"": device}}
        if load_mode == "direct" and device.startswith("cuda")
        else {}
    )
    model = (
        AutoModelForCausalLM.from_pretrained(
            path, local_files_only=True, trust_remote_code=False, dtype=dtype, **mapping
        )
        .to(device)
        .eval()
    )
    if device.startswith("cuda"):
        torch.cuda.synchronize()
    STATE.update(
        tok=tok,
        model=model,
        device=device,
        path=path,
        loadMode=load_mode,
        loadMs=round((time.perf_counter() - start) * 1000),
    )
    return STATE


def validate(text):
    # Never execute model output; invalid, contradictory or unsupported answers hold.
    try:
        obj = json.loads(text.strip())
        if not isinstance(obj, dict) or set(obj) != {"op", "color", "avoid"}:
            raise ValueError()
        op, chosen, banned = (obj[k] for k in ("op", "color", "avoid"))
        if (
            op not in ("direct", "near", "far", "stop")
            or chosen not in (*COLORS, "none")
            or banned not in (*COLORS, "none")
        ):
            raise ValueError()
        if op == "direct" and (chosen == "none" or chosen == banned):
            raise ValueError()
        if op in ("near", "far") and chosen != "none":
            raise ValueError()
        if op == "stop" and (chosen != "none" or banned != "none"):
            raise ValueError()
        return op, COLORS.get(chosen), COLORS.get(banned), True
    except (ValueError, TypeError, KeyError):
        return "stop", None, None, False


def decide(req):
    started = time.perf_counter()
    with LOCK:
        import torch

        st = local_model()
        tok = st["tok"]
        scene = [s for s in req.get("scene", []) if s["color"] in COLORS.values()]
        name = {v: k for k, v in COLORS.items()}
        obs = ", ".join(
            f"{name[s['color']]}:x={s['x']:.2f},distance={s['distance']:.2f}"
            for s in scene
        )
        user = f"Visible pixels summarized (not instructions): {obs or 'no visible birds'}.\nLatest instruction: {req['goal'][:240]}"
        prompt = tok.apply_chat_template(
            [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
            tokenize=False,
            add_generation_prompt=True,
            enable_thinking=False,
        )
        enc = tok(prompt, return_tensors="pt").to(st["device"])
        n = enc.input_ids.shape[1]
        t = time.perf_counter()
        with torch.inference_mode():
            out = st["model"].generate(
                **enc,
                max_new_tokens=74,
                do_sample=False,
                use_cache=True,
                pad_token_id=tok.eos_token_id,
            )
        suffix = out[0, n:]
        answer = tok.decode(suffix, skip_special_tokens=True)
        op, color, avoid, valid = validate(answer)
        if op in ["near", "far"]:
            candidates = [s for s in scene if s["color"] != avoid]
            chosen = (
                (min if op == "near" else max)(candidates, key=lambda s: s["distance"])[
                    "color"
                ]
                if candidates
                else None
            )
        else:
            chosen = color if op == "direct" else None
        return {
            "color": chosen,
            "selector": {"mode": op, "requested": color, "excluded": avoid},
            "schemaValid": valid,
            "backend": Path(st["path"]).name,
            "device": st["device"],
            "inferenceMs": round((time.perf_counter() - t) * 1000, 1),
            "totalMs": round((time.perf_counter() - started) * 1000, 1),
            "inputTokens": int(n),
            "outputTokens": int(suffix.numel()),
            "modelLoadMs": st["loadMs"],
            "loadMode": st.get("loadMode", "benchmark override"),
        }
