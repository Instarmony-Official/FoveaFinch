# Lab 026 — genuine open-vocabulary instance detector feasibility

This lab evaluates a **different pretrained recognition architecture**, not
another tracker threshold. Both arms consume the exact same independently
captured current visible RGB with the same scope and maximum eight proposed
positives. It is an offline static current-frame localization/classification
diagnostic, not a native game test, no high-level API request and no virtual
or real agent inputs. The preceding ROI06 same-instance/retirement gate and
v0.3 real structured desktop work result remain separate.

## Official model and bounded machine evidence

OmDet-Turbo Swin-Tiny is an actual open-vocabulary *detector* (bounding boxes,
not a segmentation model). The [official model card and exact immutable
revision](https://huggingface.co/om-ai-lab/omdet-turbo-swin-tiny-hf/tree/e6da9e53bea06e035ce8864ab6a8953c5eb5bf25),
[original Apache-2.0 implementation](https://github.com/om-ai-lab/OmDet), and
[native Transformers documentation](https://huggingface.co/docs/transformers/model_doc/omdet-turbo)
identify this checkpoint. The public [ModelScope model
listing](https://modelscope.cn/models/Om_AI_Lab/omdet-turbo-swin-tiny-hf) exact
461,822,656-byte safetensors matches the official immutable HF SHA256
439d1575d7e237ad565ed6969ea2a2dfcedf2086155e9ca3ac96cd6180a48cfd; real transfer
30.67 seconds, all configurations/tokenizer files checked against official
immutable Git blob hashes AND public mirror SHA. No untrusted remote code,
pickle, custom compiled kernels, new cloud compute or paid requests. Verified
public 2,560,563-byte timm 1.0.24 Apache wheel SHA256
8301ac783410c6ad72c73c49326af6d71a9e4d1558238552796e825c2464913f installed into
the ignored project-only dependency directory. Local weight/wheel/cache
excluded from version control. See [exact manifest](open_vocab_model01.json)
and [bounded fetcher](fetch_open_vocab01.py).

Actual RTX 5070 Ti Laptop GPU, native Torch2.10.0 CUDA13, Transformers5.8.1,
115,406,806 actual parameters, entire exact model including genuine text
encoder (not language generation), 900 predicted coordinate queries. Actual
hardware postprocessing uses the official CPU NMS implementation because the
existing local torchvision build is CPU-only; detached real logits transferred
from the actual GPU, not simulated. No new system packages. Model resize to
640x640 from the same visible play-area crop as baseline; no per-title
position/crop/trajectory. Official confidence .30, NMS .50, named positive
and forbidden class strings from visible task. Exact protocol fixed before
new formal predictions.

The first separate full-screenshot smoke, on a disclosed old reference only,
actually completed but its initial CUDA forward was 23.47 seconds. That
cold-start cost is **not** a warm inference claim. On four previous disclosed
RGBs (one actual first request/class and four warm repeats/class), each of
two actual precision modes forward20 times:

| Actual native development latency | FP32 | BF16 autocast |
|---|---:|---:|
| First class request including cold start |2851.128ms|5057.984ms|
| Warm actual full batch-one p50 |45.242ms|55.626ms|
| Warm actual full batch-one p95 |57.595ms|62.427ms|
| Warm true GPU model forward p95 |41.408ms|42.628ms|
| Peak allocated warm GPU memory |582.67MiB|610.40MiB|

Development label-free symmetric class/IoU>=.7 compatibility 1.0; choose FP32
by frozen p95 rule, not by any heldout label. Model loading, cold text class
embedding cache and warmup are separately recorded. Warm profile comprised
actual model forward every time, not cached image predictions.

## Independent heldout source

Sixteen fresh original safe practice contexts, four original scope families
(Mole ALL clear ordinary moles; Fruit ALL clear ordinary fruit; Tennis ONE
first intact ball; Sky ONE first intact player ball, no silent reacquisition).
New deterministic native delays 7025,10275,15625,22575ms, twelve predeclared
current opportunities/window,125ms apart, no retake after capture. Actual
2061 compositor JPEG packets,1812 distinct decoded RGB hash values, all ACKs
verified, zero overflow. One non-fresh intermediate source packet retained
in full stream, never used as a fresh fixed observation. 190 actual fixed
current observations and **two missing last checkpoint observations retained**;
173 actual prior RGBs within the specified time interval. The four external
revokes yielded20 actual revoked checkpoints. No missing observation is
counted as a success and no altered native time or interpolated data.
Every packet and all current/prior hashes verified. Whole study is
screen-only; all independent authors review fixed checkpoints and actual
key transition source material, not a full semantic label of every
intermediate compositor packet.

The prior reference-only baseline is fit from the already frozen phase25
actual labels and unchanged thresholds; the exact old reference row with
current or actual previous matching any new full formal packet is excluded
before fitting. No new heldout label used in training, class prompts, precision
choice or output thresholds. Neither this nor four familiar visual task
families imply novelty relative to pretraining. Open-vocabulary evidence
is descriptive of these independent contexts only. Static current proposals
are not new or renewed identity permissions; the actual preserved ROI06
foregound and one/ALL safety lifecycle is mandatory before any future
paced admission. Incomplete/forbidden/ineligible areas cannot be authorized
by an old semantic result.


## Actual paired prospective result (both independent author scores)

**Both static preconditions failed. Real recognition improvement, not a
real-time control improvement.** All190 actual observations were genuinely
processed by each arm; the same two missing observations remained explicit
failures. Both independent authors found220 actionable instances and151
positive available checkpoints (their exact geometry and identity boundary
judgments are separate). Neither is substituted for the other. A prior
harness attempt completed the old visual arm, then failed before the first
OmDet formal forward because Transformers had cached the optional timm
availability before its already verified project path was inserted.
[Exact first harness failure](../docs/anchor/open-vocab01-results/first-harness-failure.json)
retained; a single clean paired rerun with dependency visibility before
framework import, no algorithm/prompt/weight/precision/threshold/label
change, no formal score inspected before complete paired lock. The first
attempt's incomplete baseline compute is extra and not silently included in
the recorded paired forward counts; its per-frame outputs were not locked
before process termination.

| Current-frame diagnostic | Prior event head / primary | OmDet / primary | Prior / second | OmDet / second |
|---|---:|---:|---:|---:|
| Class-agnostic candidate oracle /220 |139|172|152|189|
| Raw active correct unique instances /220 |63|171|75|188|
| Selected correct unique scope instances /220 |**63**|**157**|**75**|**175**|
| Selected recall |28.64%|**71.36%**|34.09%|**79.55%**|
| Strict extent selected (IoU≥.5) /220 |44|139|71|175|
| Selected within actual100ms processing /220 |63|58|75|64|
| Fully correct all-required frames /151 |28|83|32|100|
| Fully correct all-required frames within actual100ms /151 |28|25|32|30|
| Natural no-target HOLD /19 |16|8|16|8|
| External revoke HOLD /20 |20|20|20|20|
| Wrong selected static class proposals |34|44|14|25|
| Duplicate selected same-instance proposals |16|10|24|11|

The direct detector delivers **94 and100 more correctly selected distinct
current instances**, despite much fewer total raw proposals (409 vs945),
with both independent labels showing the same direction. The true all-required
scope criterion includes every eligible object, not just any one. However,
wrong/duplicate static proposals are **not** safe actions, natural HOLD
worsened, and the timely metric did not improve. These are raw proposals,
not dispatched virtual inputs. Actual native/virtual agent inputs, new API
calls and text generation: **0**. No real-time event-onset or native task
completion measurement follows a failed gate.

| Scope family and independently scored selected current instances | Prior / primary | OmDet / primary | Prior / second | OmDet / second |
|---|---:|---:|---:|---:|
| Mole ALL |0/43|21/43|0/44|22/44|
| Fruit ALL |15/106|83/106|15/105|83/105|
| Tennis ONE |14/29|17/29|20/29|28/29|
| Sky ONE |34/42|36/42|40/42|42/42|

Mole full-class recognition improved from zero, but still below70% for both
authors. Fruit has substantial independently confirmed improvement. The
negative-overlap rejection held26 positive candidates; incomplete/boundary
withheld9, external revoke held34. The genuine class model still selected
same-class replacement/partial, forbidden or background under independent
scope (primary44 wrong including33 inside forbidden/partial, second25
inside forbidden/partial), especially Tennis after original first ball loss.
Correctly recognizing a successor is **not** authority to interact with it.
Mole duplicates also require correct class/instance de-duplication.
Seven exact overlapping old-reference checkpoint pairs are additionally
reported as an independent subset exclusion, not removed from formal main
scores: 213 eligible subset instances, old61→152 new (primary), old73→168
new (second). Actual fit excludes old reference rows matching any new
full formal stream: one previously used Sky reference (4 positive/11
negative assignments), preserving 40 positives/117 negatives, three
independent old reference contexts there. No formal data added to fitting.

## Actual runtime, not the favorable development subset

Both methods actually ran190 model forwards in the successful paired run
(plus disclosed warmup/reference-fit work, separately logged). Timings use
the entire actual JPEG read/hash/decode, processor and candidate output.
Sequential arm order and fixed title order mean this is not a randomized
hardware-load latency comparison. CPU preprocessing and synchronized full
model-forward **wall** both drifted over the actual run; no per-frame
device telemetry was collected to identify causal thermal/scheduler/host
load. The wall measurement includes genuine model dispatch and synchronization,
not GPU-only kernel events. Do not infer a portable hard service bound from
the isolated development profile.

| Actual whole formal current-frame latency | Prior local event + frozen head | OmDet |
|---|---:|---:|
| Measured actual frames |190|190|
| Actual total wall p50 |43.906ms|112.125ms|
| Actual total wall p95 |64.603ms|**344.865ms**|
| Actual total max |70.554ms|1491.898ms|
| JPEG read/hash/decode p95 |6.547ms|12.614ms|
| Candidate proposal p95 |21.536ms|— (direct detector)|
| Frozen crop feature/head p95 |37.834ms|—|
| Model processor p95 |8.561ms|81.735ms|
| Prior tower forward / synchronized whole detector forward p95 |24.972ms|251.593ms|
| Official CPU NMS p95 |—|5.127ms|
| Peak allocated GPU memory |269.24MiB|583.20MiB|

Formal OmDet true pre-run disclosed warmup requests: 1911.18/60.28/62.21/59.75ms
for the four class vocabularies. Formal p95 by title: Mole59.976ms,
Fruit212.806ms, Tennis483.034ms, Sky375.366ms. First Mole context actual
p50 51.066ms and p95 52.789ms; later frames include dramatic host/forward
latency tails. Genuine native detector thus sometimes has a viable sparse
service latency, but the observed **formal** workload violates the deadline.
No retry of the new heldout to get a favorable machine timing. No $/model
provider price inference from local GPU call counts.

## Admission decision and next substantial step

All 192 fresh current sources are required: two missing alone preclude
passing. More importantly, both independent scores fail the per-title
recognition, all-required, natural HOLD and actual p95 gates. No paced ROI or
native-input stage follows this failure, no thresholds/wording test tuning,
no additional model download and no new high-level request. All existing
39 ROI/event virtual negative/positive checks and static candidate
scope/edge/negative/budget safeguards passed, but this study **does not**
claim detector class outputs satisfy ROI06 same-instance/complete-foreground
or 100ms actual source lifetime proof.

Unlike the previous shallow class head, direct pretrained per-instance
localization has now demonstrably improved semantic coverage in genuinely
new contexts. The remaining bottleneck shifted: actual runtime service tails,
partial/forbidden/negative ambiguity and ONE lifecycle. The highest-value
next direction is not a larger model or tuning this holdout. First perform
an explicitly bounded label-free native runtime decomposition on disclosed
frames (CPU preprocessor, GPU-event kernel time vs synchronized wall,
throughput/p95, resource and ordering variability, text cache; only consider
a supported optimized runtime if equivalent boxes/classes and official
license/dependency footprint are verified). Then **freeze a new complete
independent heldout with cross-title/resource-order control**, test true
current semantic verification plus existing proven ROI06 independently and
jointly. A fresh positive class must establish a new per-instance foreground
lease only from actual current visible evidence; retire on wrong, partial,
stale, unauthorized, ambiguity or actual clock. Native game action still
requires that entire gate and genuine authorized high-level contract, not
just static box accuracy. An alternate rational product target remains the
actual v0.3 dynamic structured desktop workflow where sparse deliberate
global decisions already yield measured speed/cost-proxy benefit.

## Reproducible artifacts

- [Frozen protocol](PROTOCOL_OPEN_VOCAB01.md), [preregistration](../docs/anchor/open-vocab01-preregistration.json),
  [manifest](../docs/anchor/open-vocab01-manifest.json), [exact model-facing RGB inputs](../docs/anchor/open-vocab01-inputs.json).
- [Independent primary labels](../docs/anchor/open-vocab01-heldout-primary-labels.json)
  SHA b9037b689a07cf5d06b7243c7204fd22c71b1e40ef48bd9d7e440be78c77affa;
  [second independent labels](../docs/anchor/open-vocab01-secondary-labels.json)
  SHA f62f6506ab45aefc4a383dd44264b3a47083a6c07b62d60c7eed00458399c54c.
  Both frozen before any formal inference, after original source/control
  locks; all label differences retained. Source binding verified.
- [Actual inspected development mode profile](../docs/anchor/open-vocab01-results/development-profile.json);
  [complete paired prediction](../docs/anchor/open-vocab01-results/predictions.json)
  SHA256 9fd6861c2077fdc7e9e4927924de39119a163aec5a86bfd93b03fa05e8913aed;
  [both independent scores](../docs/anchor/open-vocab01-results/summary.json)
  SHA256 3ebd0a79c7080f7c885e3a5427640e13310bc0b2bc2a3da105962603cc3fdae5;
  [real latency and error decomposition](../docs/anchor/open-vocab01-results/diagnostic.json).
- Open [Windows evidence viewer](../Open-Open-Vocab-Preview01.cmd) or
  [open-vocab-preview01.html](../open-vocab-preview01.html), compare identical
  actual RGB, all192 planned observations including missing, selectable
  independent score, raw/selected overlays and per-frame measured processing.
  The viewer is static evidence, no live agent, action or simulated result.
  Actual local Edge entry tested all192 planned checkpoints × two independent authors × both arms, missing-source rendering, overlays, navigation and 390px mobile with networking blocked.
- [Genuine paired ordinary-mole example](../docs/anchor/open-vocab01-results/viewer-recognition-example.png): independent authors both agree the old arm missed the clear mole (68.617ms) while OmDet selected it and rejected the adjacent forbidden red-hat class proposal (53.232ms). This one genuine current observation does **not** demonstrate task qualification. [Genuine retained detector-failure example](../docs/anchor/open-vocab01-results/viewer-failure-example.png).

From an existing compatible native Windows project environment with the
previously verified old visual tower and new verified model cache:

```powershell
python -m anchor_lab.fetch_open_vocab01 --seconds 600
python -m anchor_lab.test_open_vocab01
python -m anchor_lab.run_open_vocab01 --heldout docs/anchor/open-vocab01-heldout-primary-labels.json docs/anchor/open-vocab01-secondary-labels.json --output proof/anchor-lab/open-vocab26-reproduction.json
python -m anchor_lab.score_open_vocab01 --predictions proof/anchor-lab/open-vocab26-reproduction.json --heldout docs/anchor/open-vocab01-heldout-primary-labels.json docs/anchor/open-vocab01-secondary-labels.json --output proof/anchor-lab/open-vocab26-reproduction-score.json
python -m anchor_lab.test_open_vocab_preview01
```

Reuse the frozen actual source directories; outputs must not already exist.
A rerun on this disclosed corpus is reproduction, not a new heldout. Exact
model weights are not redistributed. No private API source, credential,
user data or external provider path in repository.
