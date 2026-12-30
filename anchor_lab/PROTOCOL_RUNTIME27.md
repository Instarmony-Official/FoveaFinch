# Lab 027 — equivalent native runtime tail diagnosis (development only)

No Lab026 current formal images/labels/results are consumed as optimization
inputs, no hidden state, native input or external model. The public Lab026
recognition result is fixed. Objective: genuinely characterize and reduce
current-frame service tails **with the same detector, model weights, prompts,
score threshold .30, NMS .50, max100 raw and exact existing arena**.
Previous disclosed phase25 reference RGBs only, balanced16 exact distinct
images from independent prior reference contexts, no classification labels.
Source manifest fixed before actual model profiling, seed 27012601; four
randomized baseline passes (64 actual images), three future label-free
randomized interleaved comparison passes (48 true samples per feasible arm),
three separate confirmation passes of frozen choice vs baseline (48 each).
All images read and decoded afresh per request; no cached image features
or predictions. Contract text embeddings may be cached by the official
native OmDet model and static text tokens independently reused; this is
contract-derived content, not image or outcome.

## First actual baseline and instrumentation
Single model resident GPU, unchanged FP32 mode. Actual JPEG read+hash and
CPU decode, official PIL→Torchvision image/text processing CPU, real tensor
transfer, actual CUDA event stream interval and synchronous wall forward
time, logit copy to CPU and official NMS; no claim CUDA event equals isolated
kernel sum (host launch gaps and stream stalls can contribute). Model load,
actual first class and subsequent warmup separately. Real peak VRAM and
NVML aggregate temp/clock/utilization/free memory plus psutil aggregate
CPU/RAM and this process RSS sampled at 0.5s. No unrelated process lists.
Stop resource test if actual free VRAM below3GiB or GPU temperature>=86 C.
Do not modify system power, device, network or user processes.

## Candidate implementations
Official base: same native FP32 current model/processor full image+text,
same exact official processor and CPU NMS, no model/image output cache.
cached_cpu: exact native image_processor on CPU + previously computed
exact same immutable class/task CPU tokens copied once to GPU from
official processor. No altered image tensor, labels or class embeddings.
cached_gpu: same official DetrImageProcessor TorchvisionBackend on
current CUDA uint8 RGB, same official bilinear 640x640 resize normalization;
same cached tokens. Native verified existing CUDA operations only.
cached_cpu_tf32 and cached_gpu_tf32: same above preprocessing with
documented per-process float32 matmul "high" (TF32 on CUDA when supported)
for actual forward; weights remain FP32, class/task embeddings warmed
in identical initial default highest precision. Precision changes are
not allowed to alter functional outputs per frozen compatibility criteria.
Do not install TensorRT, ONNX runtimes, new CUDA, kernels, global libs,
native build or new model. Do not assume CUDA graphs/compilation possible
through native host-controlled dynamic text/cache paths; not part of this
bounded first experiment.

## Equivalence before timed comparison and selection
For every16 source image, official processor reference actual tensor,
text tokens, normalized decoder logits/boxes and real output returned once,
compared to each candidate after actual warmup. Exact text tensors required.
Cached CPU preprocessing must be bitwise identical; GPU official processor
max abs normalized pixel error <=.0351 (~2 intensity levels), RMS<=.005;
report exact equality percentage, no label tuning. Require same full
official postprocess detection class counts and one-to-one class-matched
IoU>=.98, score difference<=.01 for **each** frame; report raw normalized
query/logit differences (raw query ordering may shift) and unchanged
complete-arena/negative-overlap/candidate-cap selected outputs matched
under same criteria. Any failed/exception variant excluded from
timed candidate selection, preserve diagnostics and actual attempted runs.
Official baseline is unconditional; feasible arms measured shuffled within
each exact frame and repeat, source ordering randomized per pass. No final
holdout or task score seen, no retuning. Compare actual per-frame paired
wall median and p95, proportion <=100ms, CUDA stream interval, resource
and order effects, not just average warm GPU time. Confirm chosen arm
(with strictly better actual p95 and at least20% improvement, or baseline
p95>100 and candidate<=100 with meaningful lower median) in independent
predeclared shuffled confirmation order with actual baseline; must show
actual p95<=100 on confirmation and preserved equivalence, no extrapolation
to event onset. If no qualifying arm, report baseline measured controlled
service and limitations, do not gamble on new huge dependencies or repeat
the old formal set. If feasible, freeze optimized interface and only then
new separately captured completely independent source windows / blind
labels and actual paced integration using existing ROI06 safety, true
wall clock and actual class/current identity proof. No tuning prior lab26
or prospective heldout thresholds. Actual Max/API only if separately
necessary and authorized; none for this label-free runtime stage.
