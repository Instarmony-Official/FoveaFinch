# Lab 027 — exact immutable text cache improves measured tails, but not service admission

**Neither tested optimization qualified for a fresh real-time control
experiment.** The exact text-token cache is a valuable verified candidate;
rather than treating a favorable warm benchmark as real-time operation,
this lab identifies pronounced time-varying service tails on the same
previously disclosed images. No new formal game corpus, no prior Lab026
heldout tuning, no virtual/native input, no high-level API call,
no new weights/runtime package/system changes. Lab026's actual semantic
gain remains intact, as does the separate proven ROI06 same-instance
continuity result.

## Frozen, real, label-free profiling design

[Protocol](PROTOCOL_RUNTIME27.md), [16 exact disclosed reference source rows
and predeclared randomized orders](../docs/anchor/runtime27-dev-sources.json)
SHA c20f9f03869be18f485c745c511b4ee61eac95f147c5001fe8e07b6f7cb3f9eb.
4 distinct previous reference contexts per title, distinct exact decoded RGB
hashes, selected by sorted prior source identity, no labels. The prior
Lab026 formal images/results were not optimization inputs. Same verified
OmDet-Turbo FP32 checkpoint, prompts, 640x640 visible-arena resize, official
score/NMS/max output budget and exact static conservative selector as before.
Native [Transformers image processor documentation](https://huggingface.co/docs/transformers/main/en/main_classes/image_processor),
[PyTorch CUDA event documentation](https://docs.pytorch.org/docs/stable/generated/torch.cuda.Event.html)
and [float32 matmul precision documentation](https://docs.pytorch.org/docs/stable/generated/torch.set_float32_matmul_precision.html).
Only existing verified native Torch/Transformers/Torchvision/timm and
RTX5070Ti Laptop hardware. No system power or CPU scheduling setting
changes, no new dependencies. The same actual JPEG read/hash, decode, and
new current-input model forward every request, no cached image features or
outputs. Native OmDet model language embeddings can already be cached;
the new candidate only additionally precomputes immutable task/class input
tensors once per authenticated static contract.

Instrumented separate real wall parts: file read/hash, JPEG decode,
CPU preprocessing (official image+text or image-only), actual H2D
synchronized wall and CUDA event, optional official GPU preprocessing,
model forward synchronized wall and CUDA event stream elapsed, actual
readback, official CPU NMS and static candidate selection. CUDA stream event
interval is real device-clock elapsed between ordered stream events; it can
include idle/host dispatch delay, not the sum of pure kernel times. NVML
aggregate GPU memory, clock, power, utilization and temperature and psutil
aggregate host CPU/RAM and this own process RSS sampled at0.5s, no unrelated
process identities or application data. Actual sample overhead separately
recorded. GPU safety boundaries predeclared, no crossing; only one actual
model resident and sequential GPU work. All timings are instrumented
actual service wall, not theoretical throughput.

## Stage A — actual official baseline

4 passes ×16 exact old RGBs, independently shuffled source order64 actual
forwards, all64≤100ms. First actual class request2572.86ms then subsequent
class requests68.33/65.59/61.70ms (not warm timing). Source cold-load/model
metadata and all warmups in actual baseline file.

| Official baseline64 actual | p50 | p95 | max |
|---|---:|---:|---:|
| Complete current-frame service |51.848ms|59.379ms|65.090ms|
| Actual JPEG read/hash |0.336ms|0.440ms|0.517ms|
| Actual JPEG decode |2.792ms|3.235ms|4.014ms|
| Official CPU preprocess |16.480ms|19.102ms|19.792ms|
| Synchronized H2D wall |1.017ms|1.416ms|1.939ms|
| Synchronized whole model forward wall |30.125ms|35.864ms|39.543ms|
| CUDA forward stream interval |30.073ms|35.809ms|39.464ms|
| CPU official NMS |0.802ms|1.025ms|2.013ms|

This confirms stable warm service is physically possible in a short
measured interval. It is not a guarantee over sustained workload.

## Stage B — genuine input/output equivalence, no target label tuning

Four candidate arms evaluated on all16 frozen images with actual model
forwards. Same full raw output class count, one-to-one class IoU>=.98 and
score difference<=.01, identical selected boxes under those tolerances;
exact immutable text tensors; cached CPU demands bitwise exact input pixels.
GPU official processor tolerated only max normalized pixel deviation<=.0351
and RMS<=.005 in the frozen compatibility protocol. Predicted raw query
ordering/logit differences reported separately, not silently treated as
bitwise equal.

| Candidate | Full compatibility pass /16 | Pixel bitwise equal /16 | Text exact /16 | Output match /16 | Raw coord/logit max absolute deviation |
|---|---:|---:|---:|---:|---|
| cached_cpu, same official CPU image pipeline |16|16|16|16|**0 / 0**|
| cached_gpu, official Torchvision CUDA image pipeline |8|0|16|13|.994626 / 4.549603|
| cached_cpu_tf32, FP32 weights and process matmul high |16|16|16|16|.992777 / 4.456079|
| cached_gpu_tf32 |8|0|16|13|.994912 / 4.548363|

Official CUDA resize/normalize differs by about one intensity level max
(.0175071 normalized), max RMS .00632266 exceeds the fixed compatibility
bound, and 3/16 actual postprocessed detection sets fail the strict matching
test. Both CUDA preprocessing variants **rejected** before timed candidate
selection. TF32 changes pre-NMS query/logit arrays substantially (may
include reordering); its final detection sets matched within declared
developer tolerances on16/16 only. This is not universal bitwise equivalence,
nor is it used to authorize actual interaction. CPU text cache alone has
genuine exact pixel, all text token, raw coordinate and class-logit equality,
same postprocessing and selected outputs on these16 observed inputs.

## Stage C — randomized interleaved actual service, 48 paired observations per compatible arm

One resident actual model, all three feasible arms shuffled within each
same-source block, source order randomized per repeat. No cherry-picked
fast source or time interval. Later full service became nonstationary for
all arms, even the exact same previous official pipeline.

| Actual comparison | Official | Exact cached_cpu | cached_cpu TF32 |
|---|---:|---:|---:|
| Actual current frames |48|48|48|
| Actual wall p50 |116.747ms|109.015ms|112.349ms|
| Actual wall p95 |419.441ms|**247.065ms**|259.195ms|
| Actual wall max |493.389ms|418.427ms|493.277ms|
| Actual ≤100ms |19/48|19/48|19/48|
| Relative whole-wall p95 gain vs official |—|41.10%|38.20%|
| Faster same-source pairs |—|39/48|32/48|
| Median paired wall saving |—|7.499ms|3.750ms|
| CPU preprocess p95 |112.548ms|67.680ms|81.762ms|
| Synchronized forward wall p95 |274.964ms|141.673ms|177.922ms|
| CUDA event forward stream p95 |274.581ms|141.476ms|177.668ms|
| Official CPU NMS p95 |6.334ms|5.160ms|5.343ms|

The exact text cache is useful and the real paired p95 improvement is
measured, but absolute service p95 is **2.47× the agreed 100ms budget**,
and the proportion within budget did not improve. It does not qualify
for independent confirmation under the fixed rule. TF32 is neither
exact at raw query level nor faster than this candidate in measured p95;
it is not selected. No more favorable replay to force acceptance.

Order effects are reported, not suppressed: exact cached_cpu median
paired saving14.142ms when candidate first (21),6.932ms when baseline
first (27); TF32 4.771/3.465ms (19/29). Each source appears in all compatible
arms. Real total forward count304: official136; cached_cpu68; cached_gpu16;
cached_cpu_tf3268; cached_gpu_tf3216. Includes baseline64, class and
comparison warmups, all attempted equivalence forwards and actual shuffled
48-per-arm results. Zero API calls/cost estimation or text generation.

## Decisive observed resource/time pattern, no false causal claim

Progressive common slowdown, despite exactly the same16 source RGBs:
first official randomized64-try p9559.379ms; subsequent shuffled comparison
repeat-0 official p95116.142ms, repeat-1 p95447.865ms, repeat-2 p95408.794ms.
Exact cached_cpu corresponding p95121.579/152.610/403.931ms. This pattern
is not a consequence of harder unseen later visual scenes: source identities
are explicitly randomized and replayed across all modes, and the bare
official pipeline exhibits the same wall-time drift.

85 actual NVML/aggregate CPU samples, baseline sampling37 through baseline
completion, sampler maximum7.544ms (p955.903ms at all sampled instants;
sampling is auxiliary and not a per-frame mandatory operation). Max GPU
temperature83C (<86 safety threshold), minimum free VRAM >10GiB, GPU
measured core clock median~2152MHz whole experiment, no OOM, no sampler
exception. Nearest real resource samples for official fast iterations
(19): aggregate CPU median25.1%, GPU utilization median37%, GPU temperature
median80C, GPU SM clock2242MHz. Official slow iterations (29) nearest
samples: aggregate CPU median35.2%, GPU utilization15%, temperature78C,
GPU SM clock2280MHz. These sampled correlations support investigating
host scheduling/launch/CPU service variability rather than assuming a
larger model or classic GPU thermal downclock will help. They do **not**
identify an individual competing process, CPU thermal state, OS scheduling
cause, or rule out other device/resource contention. Forward CUDA stream
interval and synchronized wall are close, but stream intervals include
host launch gaps; no kernel-only attribution or causal resource claim.

## Decision and useful next step

No optimization met the absolute 100ms qualifying p95 (though exact text
token cache is bitwise verified and reduces measured p95). By preregistration,
**no new formal source acquisition or actual action-chain gate is started**.
No reprising Lab026 heldout, altering TTL or picking favorable order.
This is a successful diagnosis of unstable service and an unpassed
engineering deadline, not a benchmark win.

Retain the exact CPU task/class-token reuse as a separately verified
candidate, not current safety or realtime admission. Before more visual
model experiments, isolate native host service scheduling/bounded worker
cadence with measured resource telemetry and actual CUDA/CPU traces on
disclosed sources. Potential strategies: dedicated bounded semantic worker,
measuring single-owner inference service at realistic sparse arrival rates,
exact input reuse, resource availability and quantized scheduling, or a
supported native runtime only if it does not change functional detections.
Consider CPU runtime thread contention as a diagnostic variable, not
system priority/affinity modification; do not take over user's machine.
If no robust bounded service path at intended cadence, shift to the real
desktop work domain with slower semantic events and proven v0.3 benefit
rather than lowering game-control safety. Only a new independent complete
native-stream and actual ROI06 joint gate can support real-time game
recognition+control. No current raw detection is authorization.

## Evidence and reproduction

[Exact official baseline](../docs/anchor/runtime27-results/baseline.json) SHA
4b9d03aecdb896b836b175644639d778ff97821d153d2a53639e3b2c78765e52;
[all16-image actual equivalence tests](../docs/anchor/runtime27-results/equivalence.json);
[actual 48×3 interleaved timing](../docs/anchor/runtime27-results/comparison.json);
[complete timing and resource summary](../docs/anchor/runtime27-results/summary.json) SHA
c4fb12c3253c3058f3f82ee395f6e7b2381cf67746bfb79020973a96f58b9fbb.
No confirmation file exists because predeclared criteria failed.
[Actual per-repeat and nearest aggregate resource diagnostic](../docs/anchor/runtime27-results/diagnostic.json), with sample-time offsets and explicit noncausal limitation.
[Offline runtime dashboard](../runtime27-preview.html) · [Windows launcher](../Open-Runtime27-Preview.cmd) · [actual dashboard screenshot](../docs/anchor/runtime27-results/runtime-dashboard.png). Actual local Edge entry verified208 timed sample rows, source/arm filtering, per-frame timing detail,85 aggregate resources and responsive mobile; offline/no network.

Use project environment with existing verified Lab026 weights/timm cache
and explicitly compatible native PyTorch NVML/psutil already installed,
no new network or installation during profiling. A reproducible rerun uses
a *new* output directory and disclosed sources, not a holdout:

python -m anchor_lab.runtime27_profile --outdir proof/anchor-lab/runtime27-reproduction

The exact public model bytes/provenance remain in Lab026 manifest; weights
are ignored and not redistributed. Official source links are public;
no user credentials/relay locations/hidden provider identities in repo.
