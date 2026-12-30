# Lab 026 — frozen open-vocabulary instance detection feasibility

## Scientific objective
Test a fundamentally different genuine pretrained current-instance localizer,
rather than more ROI/candidate threshold tuning. OmDet-Turbo Swin-Tiny (official
Apache-2.0, pinned exact weights, native Transformers) returns open-vocabulary
instances and text labels from visible RGB plus the user's visible semantic
contract. No hidden state, no gameplay code/DOM/coordinates or game-specific
position logic; no remote model call. It is a detector, **not** a segmentation
checkpoint. An actual complete geometric certificate from ROI06 remains
mandatory before any virtual/native action. Existing same-instance lifetime,
100ms semantic TTL, current receipt TTL, revoke, latest-frame and foreground
safety are unchanged.

## Corpus and provenance
Independent source author preregistered 16 native local practice windows with
original four visible tasks, four fresh fixed native delays each, 12 actual
fixed checkpoints/window, 192 total; four actual revoke schedules. Exact
source and both blind independent labels locked before model inference. The
official heldout frame set is never selected by model result. Missing native
source or annotation remains a failed gate. Window capture and scoring caveat:
all predetermined checkpoints and actual key transitions reviewed; not an
exhaustive semantic audit of high-frequency intermediate packets. Prior study
source overlap is checked by full decoded RGB SHA. Old supervised reference
row is excluded from baseline fitting if **current or actual prior** equals
any actual new formal source packet; no target labels from new study used by
any model. Report all 192 and subset not exactly overlapping prior training.
The four scopes are the already-known visible task families; this is fresh
contexts, not unseen game-title or unknown pretraining generalization.

## Fixed model inputs and thresholds
The actual current visible arena crop uses the exact same existing generic
960x675 practice viewport bounds (5,119,955,631) as the old class-blind proposal
path; all coordinates mapped back to exact original RGB. No title-specific
crop or motion trajectory. Official processor fixed 640x640, native
OmDetTurboForObjectDetection, exact model manifest; no downloaded code,
remote execution, pickle, custom CUDA kernel build or new system package.
The project-only verified official timm wheel satisfies the native Swin
backbone. Official confidence .30, class-aware NMS .50, up to100 raw results.
Text descriptions, before current test source/label review:

- Mole: positive "mole"; negative "mole wearing a red hat", "red hat",
  "empty mole hole".
- Fruit: positive "whole fruit"; negative "bomb", "sliced fruit",
  "partially visible fruit".
- Tennis: positive "table tennis ball"; negative "table tennis paddle",
  "table tennis net".
- Sky: positive "pink ball"; negative "platform", "golden platform".

Raw outputs all retained. Common candidate output budget max8 accepted
positives, ranked actual score; shared complete arena bounds margin3. When a
negative detection overlaps IoU>=.25 and its confidence is >= positive
confidence, abstain (generic conservative class ambiguity rule; keep raw
positive and negative in evidence). This is not an action authorization.
Official semantic scores are not calibrated probabilities. No confidence,
prompt synonyms, resolution, geometrical thresholds, model choice or scoring
rules changed in response to heldout results.

FP32 native weights CPU official NMS, no text generation. Compare FP32 and
BF16 autocast modes only on four **previously disclosed** RGBs (four actual
cold class requests + four actual warm repeats per class per mode).
Mode selection before formal inference: choose BF16 only if all model outputs
finite, mean symmetric class-and-IoU>=.7 matching agreement with FP32
>=.80, and true warm p95 not worse; otherwise FP32. No label used. Actual
preprocessing, transfer, true vision+language forward, readback, official
NMS, cold startup/cache and peak GPU memory separately reported. A label-free
precision compatibility test is not model accuracy.

## Paired first gate (actual current frame diagnostic)
A = old phase25 transparent motion-local/global generic candidate extraction
with its same verified frozen 0.8B visual features and balanced L2 class heads
trained only on locked prior independently agreed reference candidate labels.
For each checkpoint, motion regions from actual prior65–100ms RGB if present;
otherwise bounded generic current global probe. Same actual crop cap8, old
reference-only leave-one-context-out threshold rule. No timed replay or
hidden state for either arm in this first diagnostic.

B = frozen OmDet direct detection, semantic positive/negative and common max8.
Both independently process each same exact RGB checkpoint with true actual
wall timing including JPEG decode and feature/proposal/inference. Model
loading and fixed contract warmup are reported separately. Both infer raw
visual evidence even on revoked test rows for offline diagnostics only; the
common scope output list must be empty after actual revoked source. No native
or virtual inputs. Scorer separately reports candidate ceiling, semantic
acceptance, zero-shot class false activations and all-required recall under
each independent label: a legitimate candidate point must lie in exactly one
eligible full-clear bbox with IoU>=.25 and not in forbidden bbox; strict .5
reported. A raw correct class prediction after ONE original retires is not
permission to rebind. ONE requires first original only; ALL requires every
eligible current target. Distinguish later/current raw class from timely
event-at-onset and never infer control from this static diagnostic.

Precondition for additional paced ROI shadow gate: two independent scores
both show >=70% per-title and overall current strict-scope instance recall
at IoU .25, >=70% all-required checkpoint coverage; >=90% natural no-target
HOLD, actual current processing p95<=100ms, all formal sources complete,
zero scope outputs after revoke. At least one genuinely eligible instance
each title, no missing source. False raw activations are reported; none is
an actual action. If this precondition fails, **stop** (do not tune prompts,
confidence, swap model, train on heldout, run native clicks or declare
benchmark victory). If precondition passes, one bounded actual paced ROI06
same-source test with strict prior lifetime+full geometry+current TTL,
existing synthetic faults, true 100ms first-event, >=70% all-target/instance,
>=90% natural hold, zero unsafe/revoke/retired/rebound output and >=20Hz
actual source consumption. Only a subsequent separately authorized real
semantic high-layer contract and passed joint gate could admit isolated
native actions; this lab never requires a new Max/API request. Real prices
remain unknown and local GPU counts are not monetary cost.

## Scientific limits
No shortcut using old known game implementation, hidden game state or source
labels to create detector coordinates. Exact same source and output budget
for A/B; baseline is its proposed current classifier diagnostic, not claimed
to recreate asynchronous event scheduling. B's classifier can see global
arena at native network input; A uses local current RGB, as designed; report
difference rather than hiding. Raw all detections vs top8 and scope-eligible
counts separately. This is not full native game scoring or commercial
Skydive superiority. Preserve all failures and actual model outputs.
