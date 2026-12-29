"""Reproduce cold initialization and warm end-to-end timing for the exact same full-precision model.
One model per process. No additional weights, inference services, or persistent GPU allocations."""

import argparse, json, os, time
from pathlib import Path
from subprocess import run, PIPE

ROOT = Path(__file__).resolve().parent
PROMPTS = [
    "只拍珊瑚红色的鸟",
    "改主意了，不拍红鸟，换成湖蓝色",
    "Choose the paper bird closest to the band, excluding yellow.",
]


def child(mode):
    start = time.perf_counter()
    import torch
    import planner
    from transformers import AutoTokenizer, AutoModelForCausalLM

    imported = time.perf_counter()
    path = planner.modelpath()
    torch.set_num_threads(2)
    t = time.perf_counter()
    tok = AutoTokenizer.from_pretrained(
        path, local_files_only=True, trust_remote_code=False
    )
    tokenized = time.perf_counter()
    dev = "cuda:0" if torch.cuda.is_available() else "cpu"
    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    args = dict(local_files_only=True, trust_remote_code=False, dtype=dtype)
    if mode == "direct":
        args["device_map"] = {"": dev}
    model = AutoModelForCausalLM.from_pretrained(path, **args)
    loaded = time.perf_counter()
    model = model.to(dev).eval()
    torch.cuda.synchronize()
    on_gpu = time.perf_counter()
    planner.STATE.update(
        tok=tok, model=model, device=dev, path=path, loadMs=round((on_gpu - t) * 1000)
    )
    scene = [
        dict(color=c, x=x, distance=round(abs(x - 0.5), 2))
        for c, x in zip(["coral", "teal", "gold"], [0.25, 0.52, 0.65])
    ]
    rows = []
    for goal in PROMPTS * 2:
        rows.append(planner.decide(dict(goal=goal, scene=scene)))
    result = dict(
        mode=mode,
        importMs=round((imported - start) * 1000),
        tokenizerMs=round((tokenized - t) * 1000),
        loadMs=round((loaded - tokenized) * 1000),
        toDeviceMs=round((on_gpu - loaded) * 1000),
        initMs=round((on_gpu - start) * 1000),
        gpuPeakAllocatedBytes=torch.cuda.max_memory_allocated(),
        rows=rows,
    )
    print("RESULT " + json.dumps(result), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--child", choices=["copy", "direct"])
    p.add_argument("--order", default="copy,direct")
    a = p.parse_args()
    if a.child:
        child(a.child)
    else:
        import sys

        rows = []
        env = dict(
            os.environ,
            OMP_NUM_THREADS="2",
            MKL_NUM_THREADS="2",
            OPENBLAS_NUM_THREADS="1",
            TOKENIZERS_PARALLELISM="false",
        )
        for m in a.order.split(","):
            log = ROOT / "proof" / f"load-{m}.log"
            with log.open("w", encoding="utf8") as f:
                r = run(
                    [sys.executable, "-u", __file__, "--child", m],
                    cwd=ROOT,
                    env=env,
                    stdout=f,
                    stderr=f,
                    timeout=240,
                )
            if r.returncode:
                raise RuntimeError(log)
            z = json.loads(
                [
                    s[7:]
                    for s in log.read_text(encoding="utf8").splitlines()
                    if s.startswith("RESULT ")
                ][-1]
            )
            rows.append(z)
            print(m, z["initMs"], [x["inferenceMs"] for x in z["rows"]], flush=True)
        (ROOT / "proof" / "latency-load.json").write_text(
            json.dumps(rows, indent=2), encoding="utf8"
        )
