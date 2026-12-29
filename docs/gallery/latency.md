# Local GPU latency and why we kept model quality

## Load the same weights in two ways

Same BF16 Qwen3-4B-Instruct-2507, same laptop GPU, same prompts, fresh independent process for each path, PyTorch bounded to two CPU threads. First order was copy then direct; second order reversed to reduce file-cache/order bias. Each process generated the same six selectors in the same order. No smaller model or precision reduction.

| Order / mode | Process import + model initialization | Weight load | Additional device transfer | Warm generation median (last five) |
|---|---:|---:|---:|---:|
| 1 · CPU → GPU copy | 37.174 s | 23.991 s | 3.318 s | 0.736 s |
| 1 · direct CUDA map | 17.757 s | 7.238 s | 0.005 s | 4.631 s |
| 2 · direct CUDA map | 19.293 s | 8.716 s | 0.005 s | 3.487 s |
| 2 · CPU → GPU copy | 42.005 s | 24.815 s | 3.639 s | 2.142 s |

Initialization includes Python imports, tokenizer setup, checkpoint loading and synchronized placement; it **does not** include first generation. Direct mapping cut these two initialization comparisons by approximately 52–54%; both routes produced identical six color/hold results. Peak allocated tensor bytes approximately 8.17 GB direct vs 8.23 GB copy. Warm generation varied substantially, with CPU-copy faster in both samples. These are two order-crossed observations, not a randomized statistical speed guarantee; OS file cache, thermal state and concurrent host workload were uncontrolled. For a long-running service we retain copy as default; short sessions can try direct and measure their own trade-off.

- [First order raw log](load-order-copy-direct.json)
- [Reversed order raw log](load-order-direct-copy.json)

Enable the opt-in, same-weights load path in a project's PowerShell (requires accelerate; already installed on tested machine):
~~~powershell
python -m pip install accelerate
$env:FOVEA_LOAD_MODE='direct'
python serve.py
~~~

For a normal run omit the variable or use `$env:FOVEA_LOAD_MODE='copy'`. `FOVEA_CPU_THREADS` defaults to 2 in the local inference process and can be set to 1–16. These process-local options do not change system-wide GPU or CPU settings. Stop the server when not needed to release VRAM.

The direct path is *not* a faster warm decoding or general cognition claim. The 28-question syntax A/B in [syntax-ab.json](syntax-ab.json) confirmed short output can lower local generation time but lost semantic reliability; full JSON retained. The stricter schema now also refuses a nearest/farthest proposal that simultaneously names a direct target, and any stop proposal that names a target/exclusion. The contract regression checks all 28 previously successful JSON selectors.

## Reproduce
~~~powershell
python planner_tests.py
python latency_probe.py --order copy,direct
# Save proof/latency-load.json under a distinct name before the next test.
python latency_probe.py --order direct,copy
python latency_syntax.py
python -m gallery.vision_speed
~~~

No paid API, quantization, model switch, cloud compute or hidden coordinates. Raw measurements are retained because model throughput, initial loading and scene reaction are distinct clocks.
