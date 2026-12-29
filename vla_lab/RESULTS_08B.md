# Lab 016 — actual 0.8B action-model admission (failed)

**The exact official GameScaling-0.8B-S3 model is now locally available and genuinely ran. It did not pass the prospectively frozen speed or semantic admission gate.** No actual key/mouse events, game scores, training, cloud inference, or claim to beat Skydive. A candidate's correct action syntax or successful model acquisition is not action capability.

## Verified domestic transfer, actual not projected

The official public ModelScope mirror metadata matched the exact upstream HF LFS SHA256 and 2,214,590,296-byte length. A single 1 MiB range exactly matched an existing verified local segment. The previous independently verified 128 MiB segment was reused (the older separate 30,408,704-byte partial overlapped and was not added to progress). Ordinary two-request concurrency with a shared 4 MiB/s limit delivered the other **2,080,372,568 bytes**, 16 exact HTTP 206 range requests without any retry, 429, or alternate source. All 17 frozen original segment hashes independently matched. Exact full SHA256 **d553c0796833691e32277a937db649eaac39bae9a0028a63c964c12a261c2dfa**, complete model atomically promoted and reverified. Total 515.719s (8m36s) including assembly and final rehash, 3.847 MiB/s effective persisted-body throughput; the separate 1MiB identity probe is not counted as required model data. All new downloads stopped naturally, no GPU or paid service required. [Actual all-range transfer trace](../docs/vla/shadow-08b/modelscope-transfer.json) · [Source and bounded resume design](RESUME_DESIGN.md).

This success does not erase the earlier Lab 014/015 network and ephemeral scratch failures, or their duplicated network overhead. The earlier local/Library partials are retained rather than counted as multiple copies of the same completed checkpoint.

## Test and actual runtime

Fixed [Lab 014–015 30 independent visible windows and admission protocol](README.md), six original native safe practice titles, 30 pre-inference labels, original raw PNGs resized to the exact previously established 640×450 JPEG90 model representation. Actual known cursor position and previous **no gameplay input** history encoded as five no-op blocks; action-only official empty-thinking prefill, 200ms block with six 33ms groups, BF16, original sampling temperature1/top-p1, no hidden state or scoring. Fresh practice windows are not guaranteed model-training holdouts; training title/mechanics overlap remains unknown. No tuning on these 30 evaluation labels. This model's 0.8B name refers to the upstream backbone; the exact BF16 checkpoint contains approximately 1.107B total parameters including the visual components. Results do not establish 2B, larger models, other backends or different live-history behavior.

Native Windows RTX 5070 Ti Laptop, 12,227 MiB, Blackwell compute capability 12.0, CUDA-enabled Torch2.10.0+cu130, Transformers5.8.1. Verified all 474 checkpoint tensors, no missing/unexpected/mismatched/errors and all model parameters on cuda:0. Transformer's own message reports **torch fallback because optional flash-linear-attention/causal-conv1d are not installed**. No WSL, system packages, new model compression or fast-kernel installation. Initial real load showed all 474 tensors before a local JSON serialization failure for Transformers loading-info sets, before any model request. Fixed only exact diagnostic serialization (nonempty issue lists still fail) and atomic logs; then reran the unchanged model admission, not a retry of observed test outputs. The serialization bug and cold failure remain documented.

Actual official checkpoint verification 1.507s, cold native model/processor load 2.509s; independent first calibration request 10,358.884ms full shadow, separate from 30 measured rows. Formal run 95.434s after preflight (cold load + one calibration + 30 test requests + cleanup), all **31 model requests** actual. End-to-end shadow excludes original live screen capture, current-pixel independent actuation checks and real input because this is offline replay. Cold max CUDA allocated3,248,319,488B, 30 warmed requests max2,499,176,960B; overall peak reserved3,334,471,680B. GPU freed after test. Actual 78,265 input / 866 generated tokens across 30 scored rows, excluding calibration; median 29 generated tokens.

## Pre-registered admission: not passed

| Gate | Actual | Condition | Result |
|---|---:|---:|---|
| Actual measured windows | 30/30 | All 30 | Pass |
| Native format validity | 29/30 | >=29 | Pass |
| Full end-to-end warmed shadow p95 | 2,811.203ms | <=500ms | **Fail** |
| Independent semantic applicable or justified hold | 11/30 | >=21 | **Fail** |
| Independent meaningful actions on feasible opportunities | 0/26 | >=13 | **Fail** |
| Actual inputs | 0 | 0 | Pass (shadow only) |

26/30 parsed proposals were scoped as virtual ordinary input; three prohibited keys and one invalid six-group format were rejected by the test guard. Blinded independent evaluation consumed only prior labels and scope/projected event records; the evaluator had no model identity or latencies. **24/30 actual native-valid zero-event blocks**, of which 11 were appropriate safety holds. 14 proposals were safe but nonapplicable; 5 invalid or unsafe under visible labels (the three rejected unauthorized keys, one malformed output, one expired note press). The other movement was an unconvincing approach outside visible target regions; do not count endpoint displacement alone as useful progress. The meaningful-rate failure is independent of latency: audit evaluated the frozen observations without timing information. This is a conservative negative result for this exact model and protocol, not a proof that the model cannot act under any different input/history, or that every game is beyond 0.8B.

[Raw all-30 actual generated continuations and full timings](../docs/vla/shadow-08b/result.json) · [Blind proposal packet](../docs/vla/shadow-08b/blinded-proposals.json) · [Independent audit all 30 reasons](../docs/vla/shadow-08b/semantic-audit.json) · [Machine-generated gate summary](../docs/vla/shadow-08b/summary.json). Exact result/proposal/audit hashes are linked in the summary. All failures, holds and scopes retained.

## Actual wall-clock breakdown, no cherry-picking

| Stage, same 30 formal requests | p50 ms | p95 ms |
|---|---:|---:|
| Raw five-history+current image load/resize/JPEG | 128.760 | 149.128 |
| Official processor | 42.297 | 46.326 |
| Native CUDA transfer | 4.631 | 5.306 |
| Actual native model generation | 2,553.209 | 2,634.497 |
| Decode/parser/virtual scope | 0.176 | 0.242 |
| **Complete offline shadow cycle** | **2,738.832** | **2,811.203** |

Max complete cycle 2,997.075 ms. Independent 3-request **calibration diagnostic** uses the separate earlier 4 actual calibration images, same 1,993 input tokens and action-only prompt; not one of the 30 frozen evaluation windows. A first-forward CUDA sync hook and token timestamps instrument generation and may add overhead. Cold first calibration in this process: TTFT 3,634.744ms, 1,856.616ms until first forward started, 1,557.054ms first forward. Two warmed calibration rows:

| Instrumented separate calibration | Request 2 | Request 3 |
|---|---:|---:|
| Until first model forward starts (host/setup plus sync) | 982.120ms | 1,012.052ms |
| First synchronized model forward/prefill | 388.570ms | 395.055ms |
| Time to first output token | 1,371.745ms | 1,408.789ms |
| First-to-last token (28 gaps) | 949.196ms | 956.339ms |
| Whole generation | 2,321.661ms | 2,365.773ms |

[All three separate instrumented rows](../docs/vla/shadow-08b/profile.json). No optimized latency claim. The long pre-forward host component deserves attention: the installed Transformers stop-string criterion enumerates the tokenizer vocabulary and constructs its cache key on each invocation, even on a cached embedding. CPU-only diagnostic with the same local exact tokenizer/stop marker constructed the identical criterion four times: **1005.509, 1050.196, 1058.409, 1018.508ms**, no model load or inference. [Host-only measurement](../docs/vla/shadow-08b/stop-string-host-only.json). Reusing the criterion object may remove this setup cost but requires a matched actual same-input/same-sampling/output/termination A/B; no end-to-end saving is measured here. The ~0.4s 4-image warm prefill and ~0.95s decoding remain even if that overhead is removed.

## Next research priority

1. Do a small matched calibration A/B of reusable **same** stop criterion (not a shorter reasoning/output limit or earlier truncation); verify identical token sequence, stop outcome and actual timing under same runtime/model seed. Charge one-time criterion construction to cold start; test mixed prompts and interleaved calls before adoption. Keep the frozen failed evaluation unchanged. Distinguish previous history representation caching from model prefix/KV reuse, which is not safe when input history/active contract changes unless exact prefix and state identity are proven. Faster generation alone cannot remedy 0/26 meaningfully appropriate actions.
2. **Higher-quality action model admission first.** Public ModelScope API already returns exact [2B metadata](../docs/vla/shadow-08b/modelscope-2b-metadata-only.json): GameScaling-2B-S3 file rev `1dc5c67fd181790d3b99cf483ffcbc1a64019002`, 5,443,677,680B, SHA256 `97018239265aed03c16afa0f2acb035a428a3e66195a20518cf3c14dcfe289e8`, matching upstream HF exact revision `fcfc1e90b83eed3e914bb74eb217ff2d7cafd702`. No 2B weights downloaded or inference here. At the observed 0.8B effective full-transfer rate, 2B approximately 22–23min is a projection only, with fully pinned ranges/hash, separate authorized bounded transfer and 12GB GPU fit check. Use an additional independently authored frozen cross-title admission set before interpreting ability; retain old 30 as disclosed matched context. Test effect of truthful no-action history on unactuated replay without replaying previously scored examples to tune prompts. Do not let either model run actual inputs before safe semantic/latency gates.
3. Hardware optimization only after viable semantic policy. Installed triton-windows3.7.0.post26, GPU Blackwell 12.0; upstream [FLA supported installation note](https://github.com/fla-org/flash-linear-attention/blob/main/INSTALL.md) specifies Triton >=3.7.1 for Blackwell, so current version is below that verified prerequisite. No FLA/causal-conv1d module or verified existing native CUDA extension compiler route. [Official vLLM installation guidance](https://docs.vllm.ai/en/stable/getting_started/installation/gpu/) does not support native Windows directly; do not change OS/WSL for this preliminary admission. A native compatible, isolated and pinned backend or faithful local quantization/vision projection conversion warrants independent same-task output, latency and memory validation, not an extrapolation from datacenter H200 results. If the larger action model also lacks meaningful behavior, reconsider the action-model family and use genuinely general vision/motion/control primitives with high-level semantic contracts instead of blind size escalation or game-specific scripted solutions.

## Reproduce

```powershell
# Read the exact archived result, independent blinded audit and frozen inputs.
python -c "from pathlib import Path; Path('proof/vla-shadow').mkdir(parents=True, exist_ok=True)"
python -m vla_lab.score_shadow aggregate docs/vla/shadow-08b/result.json docs/vla/shadow-08b/blinded-proposals.json docs/vla/shadow-08b/semantic-audit.json proof/vla-shadow/replayed-summary08b.json
python -m vla_lab.test_loading_diagnostics
# With exact verified 0.8B weights and original local raw frames:
python -m vla_lab.run_shadow 08b --label another08b --seconds 900
# Or reproducing the public JPEG model inputs, measure distinct input prep cost:
python -m vla_lab.run_shadow 08b --label replay08b --seconds 900 --public-frames
# Separate diagnostics, independent earlier calibration frame set required:
python -m vla_lab.profile_shadow --label profiling08b --seconds 120
python -m vla_lab.profile_stop_host --label stopsetup08b
```

Neither archived analysis nor shadow inference sends real device input. No real-input or high-planner comparison is authorized by this result.
