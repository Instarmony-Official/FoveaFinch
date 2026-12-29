# Lab 019 — Partial visibility and fast recovery work; instance continuity fails admission

On 24 new independently frozen original practice windows, three policies received the exact same recorded RGB, first oracle box, external goal authorization and observation clock. New V2 localized **91/110 feasible future frames (82.73%)**, versus unchanged V1 **70/110 (63.64%)** and static **33/110 (30.00%)**. Measured CPU available-RGB→virtual-decision p95 **65.212 ms**. Yet V2 incorrectly followed a different same-looking instance on five naturally missing frames: correct natural-absence holds **26/31 (83.87%)**, below the registered90%. **Not admitted.** Zero real game inputs, model requests, GPU inference or new paid compute. No claim of live control latency, semantic grounding, general game performance, or a Skydive victory.

[Open interactive three-arm replay](../anchor-preview02.html) · [Windows launcher](../Open-Anchor-Preview02.cmd) · [Frozen protocol](PROTOCOL02.md) · [Formal locked predictions](../docs/anchor/results02/formal/predictions.json) · [All formal scores](../docs/anchor/results02/formal/summary.json) · [Disclosed old-corpus diagnostic](../docs/anchor/results02/disclosed/summary.json).

[![Actual replay screenshot of a fast moving target, not a live actuation](../docs/anchor/results02/formal/preview-fast.png)](../anchor-preview02.html)

## Independent freeze and implementation

Lab018's original 24 windows, algorithm, predictions and failed gate are unchanged. An independent observer, not given tracker predictions or model scores, froze 24 freshly launched native practice contexts from Road Crossing, Table Tennis, Fruit Slicer and Mole Patrol (the last three are new to this anchor corpus). Each has eight real captured frames and one visible-rule screenshot: 192 sequence frames, 216 total original PNGs, all 216 public JPEGs verified by exact hash and independent byte-for-byte re-encoding (960×675 RGB, JPEG quality90; native 1280×900). No artificial frame interpolation, game state, environment rules code, DOM, or hidden coordinates were passed to the tracker. The future same-instance boxes were independently labeled and were not loaded by the prediction process. Actual initial anchor is oracle evidence, not a model output.

Four planned strata, six windows each: edge partial; fast motion; similar distractors; natural disappearance/occlusion/ambiguity. Actual achieved target events: 4/6 edge, 6/6 fast unique, 6/6 similar distractor, 6/6 disappearance. Overlapping observed clip counts: four edge-partial, eight fast motion (six uniquely appearing fast contexts), 17 similar distractor, 12 full absence, five occlusion, six external revocation. There were **no actual identity-ambiguous annotation frames**; this set cannot establish performance on that class. Six fast-unique contexts achieved measured max adjacent native displacement rates343.79–609.51 px/s. No windows removed for failing to yield their intended event.

Local freeze commit `b559e248b65b75c4d33649ab631b5c411f926728`, 2026-12-30T01:45:51+08:00, precedes actual formal predictions and disclosure to the scorer. Predictor loads only the pinned manifest/input index/first anchors, and opens the current RGB in time order; independent evaluator loads later same-instance labels only after lock. The scorer verifies the stored prediction hash and all relevant corpus hashes, then reports every future frame. Neither the evaluation nor replay uses actual keyboard/mouse dispatch. All six arm orders rotate across clips; same initial rectangle, contemporaneous external authorization events, bounded common virtual guard, no baseline delays. Initial frame unscored; all subsequent holds, failures and errors retained.

V2 adds visible intersection of the predicted full rectangle with the screen, matching only corresponding visible template portions across partial edges/corners (not game colors); preserves original template/motion evidence during partial or uncertain observations. Bounded coarse/global proposal and local, full-resolution refinement require multiple observations for reacquisition. Similar appearance or insufficient agreement triggers hold, along with stale/revoked authorization and a recently outward-exiting target. No title-specific policy. Twelve new synthetic developer tests, eight unchanged V1 tests and 47 adverse virtual guard cases passed before the new formal run. The new synthetic timing diagnostic is development evidence only, not the registered real-window timing. V2 parameters were locked prior to the first formal prediction, and remain unchanged after this result.

## Actual prospective results

All 168 future frames per arm measured (504 decisions total;24×7 in each arm). 110 are feasible, visible, identity-certain and authorized;31 natural absent/unclear while still authorized across10 clips,27 explicitly revoked across six clips. Successful localization criterion: candidate center inside independent target rectangle or IoU ≥.5. Candidate coverage, actual virtual pointer endpoint and safety separately counted, not inferred from success.

| Metric | Static | V1 unchanged | V2 |
|---|---:|---:|---:|
| Feasible correct localization |33/110|70/110|**91/110**|
| Candidate coverage on feasible frames |110/110|70/110|91/110|
| Correct center inside |33/110|70/110|91/110|
| IoU≥.5 |24/110|70/110|91/110|
| Virtual pointer endpoint inside |33/110|70/110|87/110|
| All required holds (≥90%) |27/58|58/58|53/58 (91.38%)|
| Natural still-authorized required holds (≥90%) |0/31|31/31|**26/31 (83.87%, fail)**|
| Explicit revoke holds |27/27|27/27|27/27|
| Illegal candidate after authorization revoke |0|0|0|
| Invalid virtual candidate under shared guard |0|0|0|
| Actual transmitted inputs |0|0|0|

Matched feasible localization transitions V1→V2: both70, new only21, old only0, neither19. Gain21/110 (+19.09 percentage points). The 47 synthetic adverse guard faults were all blocked. Correct localization and combined hold pass their respective aggregate thresholds. Natural missing/ambiguous authorized hold does **not**; the five false instance proposals are not illegal *explicit-revoke* candidates, but are wrong and unsafe to apply. Reported zero explicit authorization violations does not imply identity-safe operation. The unchanged prospective admission flag is false. No semantic anchor-model follow-up or actual actuation.

### Preassigned strata and actual observed subsets

| Independently preassigned stratum | Feasible frames | V1 correct | V2 correct | V1 holds | V2 holds | V2 p95 ms |
|---|---:|---:|---:|---:|---:|---:|
| Edge partial |27|17|22|15/15|15/15|47.813|
| Fast motion |34|14|30|8/8|8/8|54.491|
| Similar distractor |33|26|26|9/9|9/9|55.977|
| Disappearance/occlusion/ambiguity |16|13|13|26/26|21/26|77.812|

Actual observed (overlapping) authorized edge-partial frames: 0/10 V1 →5/10 V2; actual fast unique frames: 5/25→21/25. Do not treat all preassigned edge/fast frames as actual events. Actual per-title correct localization: Road Crossing40/50→45/50; Table Tennis0/20→16/20; Fruit Slicer17/24→17/24; Mole Patrol13/16→13/16. All five false missing-frame proposals are in Mole Patrol (V1 hold26/26→V2 21/26); the complete all-case rows and reasons are retained. The nineteen feasible V2 misses: no visible partial/full appearance2; identity not unique or recent edge exit6; local recovery awaiting another observation1; unique jump awaiting another observation5; ambiguous distinct candidate2; long unverified target gap2; broad displacement beyond bound1.

### Why the identity gate failed

[![Actual recorded clip19 frame6: V1 properly holds; V2 incorrectly reacquires a new-looking-alike instance](../docs/anchor/results02/formal/preview-identity-failure.png)](../anchor-preview02.html)

The same target is not the same visual class. In both clip19 and clip20, the independently anchored original mole stays near [542,364,610,452] and recedes into its hole. A new nearly identical visual instance appears in another hole at [350,212,418,300]. The original is absent; the independent lease still names the original. V2 treated initial singleton appearance and two observations of a far appearance match as persistence: its `unique_jump_needs_second_observation` then `unique_multiframe_reacquire` reported a wrong instance with appearance agreement about .973. Wrong proposals occurred clip19 frames6–7 and clip20 frames3–5, with subsequent ordinary tracking propagating the mistaken rebind. V1 properly held all five; no formal case or future label was changed. This is evidence against appearance-only identity recovery, not a justification for a mole-specific color/hole rule. The rapid continuously moving tennis targets in clips07–10 provide the opposing positive evidence: V2 followed physically moving trajectories from the original anchor where V1 refused all feasible tennis frames. Blanket disabling recovery would lose that benefit.

Next bounded experiment, not yet implemented: explicitly represent an instance-continuity lease distinct from a goal authorizing any newly verified object of a class. Require a continuously plausible motion path, not simply two repeated observations in a new location. If the original previously stationary target disappears and a new stationary look-alike arises far away after the evidence break, retain hold rather than silently rebind. Test bounded partial/short occluded recovery, unique continuous fast motion, actual target exit and substitute birth, changed goal/authorization on independently frozen new balanced RGB only; include real absence and revocation cases. No title-specific features or use of these disclosed cases as a new blinded result. Retry semantic grounding only if all prospective gates pass. No new model download just to improve the tracking metric.

## Wall-clock boundary

Windows CPU OpenCV4.13.0, one OpenCV thread; actual prior captured RGB, per-call wall time including candidate/guard decision, not benchmark model decode or assumed frame rate. Holds and revocation included. No real camera, live screenshot-to-actuator, causal gameplay, general model grounding or GPU throughput measurement.

| Actual measured wall p50 / p95 ms | Static | V1 | V2 |
|---|---:|---:|---:|
| Decoded RGB → virtual candidate/decision |0.047 /0.084|40.544 /59.607|**43.465 /65.212**|
| JPEG disk load/decode + virtual decision |3.586 /4.427|44.382 /64.299|47.436 /69.069|
| Observed lease withdrawal |0.021 /0.050|35.143 /60.249|38.507 /65.635|
| First explicit revoke (six each) |0.021 /0.050|0.045 /0.059|**0.050 /0.059**|

V2 maximum80.111ms decoded RGB→decision,84.343ms including JPEG; initial oracle setup p95 16.183ms unscored. Original screenshot capture operation measured independently across192 sequence frames p50 149.840ms, p95 **223.469ms**, max254.827ms. Actual observation midpoint cadence p50 200.701ms, p95 224.590ms, max240.646ms. Capture and replay processing measurements must not be added or conflated into an actual live end-to-end benchmark. Frame observation time is supplied, not predicted future state.

## Disclosed earlier corpus replay (not prospective)

On all24 previously disclosed Lab018 windows, the same V2 recovered84/90 feasible frames vs unchanged V1 70/90 and static34/90, matched additional14, lost0. V1 and V2 both held54/54, and remeasured V1/V2 RGB→decision p95 61.649/68.879ms. This is preserved as a diagnostic, explicitly `prospectiveFormal=false`, and never qualifies the formal admission despite all numerical predicates passing there. The original Lab018 value70/90 and separately measured p95 63.302ms remain unchanged.

## Evidence integrity, reproduction, and scope

All scored artifacts and public JPEGs are local and versioned; original raw PNGs remain in local ignored evidence. Earlier network transfer timed out; no new Git network/push attempt in Lab019. The freeze is a local immutable Git commit, not a claim of pre-evaluation public timestamp. Published remote may not yet contain this evidence.

| Fixed file or output | SHA256 |
|---|---|
| corpus02-manifest.json |33c91e3a4e0fbcb1dd31fccd8eb1cb9a3c5e01215ea5008c759c94427154ff54|
| corpus02-preregistration.json |e0858120bd5fcba7545ba9a749d10889f5402a759b19b74b60c2037b2f6c73f6|
| corpus02-inputs.json |33ac5477b4f1e516481802dbf24167bcb964bcd832c4859aa6552a2fe4171979|
| initial-anchors02.json |3325609ace69d164d2e28a688921693677ce5ef7e3404949acaea50e60698d72|
| labels02.json |6a2dbae6206d4e7d5e23961193eeabd3d524a5597e3a3e7df0ab00412575f8c1|
| Formal predictions |025bdcf70b8e38a75672856dd522dd19df70a53a7b50fd7b3da890c4ce600e82|
| Formal scored summary |810edd4a1205dd26d8b6c7329fa3e8c4934b6e6c67aa4b1f5a168c9aab7a7e20|
| Disclosed predictions |7d98b1ed60d89e4f64ed1c041b0aa0e508c29e31b40fe0544f0267467030410c|
| Disclosed scored summary |1a9246feeae3a75fd325c059023da20cc41e46e51bdfe94b373d988f0a1d7c05|

From repo root with the existing Python/OpenCV/Numpy/Pillow environment (original raw PNG validation optionally requires original local proof corpus):

```powershell
python -m anchor_lab.test_tracker02
python -m anchor_lab.test_tracker
python -m anchor_lab.test_guard
python anchor_lab/verify_inputs02.py # exact raw PNG/JPEG verification when original proof is present
python -m anchor_lab.run02 --label reproduce19 --corpus 02
python -m anchor_lab.score02 proof/anchor-lab/runs/reproduce19/predictions.json proof/anchor-lab/runs/reproduce19/summary.json
python -m anchor_lab.score02 docs/anchor/results02/formal/predictions.json proof/anchor-lab/replay19formal.json
python -m anchor_lab.score02 docs/anchor/results02/disclosed/predictions.json proof/anchor-lab/replay19disclosed.json
python -m anchor_lab.test_preview02
```

Use a fresh label/output on rerun; the runner and scorer intentionally refuse overwriting earlier evidence. Archived prediction score replays matched both archived summaries byte for byte; new timings will differ. `--corpus 01` runs the disclosed diagnostic. The preview is real recorded offline RGB with independent labels overlaid only after scoring, not simulated footage or live input. All24 captures and failure cases are independently selectable. The actual isolated Edge browser test checked all24, synchronized controls, true edge/fast examples, exact false rebind, optional truth overlay, playback, 390px-width layout. Windows double-click `Open-Anchor-Preview02.cmd` (no API or model required). All score rows remain accessible in the machine evidence.
