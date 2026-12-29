# Lab 018 — real moving visual anchors: fast, conservative, nearly qualified (not admitted)

**From one independent visible oracle anchor, the generic RGB tracker located 70/90 feasible future frames versus static coordinates 34/90, and held correctly on 54/54 required-hold frames.** Actual available-RGB-to-virtual-decision p95 **63.302ms**, but the registered spatial gate requires72/90. The 77.78% correct localization misses by two feasible frames: **offline gate not passed**, no new semantic-model inference or real key/mouse input. This is not an assertion of model grounding, native game score, Skydive leaderboard win or causal live closed-loop success.

[Open offline interactive result](../anchor-preview.html) · [Locked actual prediction records](../docs/anchor/results01/predictions.json) · [All-case independent scores](../docs/anchor/results01/summary.json) · [Freeze protocol](PROTOCOL.md).

[![Selected recorded train-switch frame: static coordinate stale, generic pixel proposal follows correct same locomotive; no actual pointer movement sent](../docs/anchor/results01/preview-screenshot.png)](../anchor-preview.html)

This is a screenshot of the real offline evidence viewer at clip20 frame6, not a rendered claim of live gameplay. Independent score-region overlays are shown only after the tracker finished, in the viewer. All 24 clips, including edge-clipping failures and authorization withdrawals, are selectable; playback follows recorded midpoint intervals, not a demonstration of actual input dispatch.

## Input and method preregistration

Independent author preregistered 24 disjoint capture slots in six safe original local native noncompetitive practice runs: Falling Notes (6), Road Crossing (6), Sky Hopper (3), Traffic Control (3), Train Switch (3), Tower Stack (3). Four titles were new to the earlier VLA windows. Windows within the same title run are correlated, not twenty-four independent complete game episodes; model-training title/mechanics overlap is irrelevant to the no-model tracker but unknown for any future learned policy. All 24 initial anchors valid (no dropped failures). One stopped car clip kept as registered, not characterized as moving. Pilot visual inspection and fixed anchor selection descriptions were authored independently before tracker inference; labels are visible pixels only, no hidden state/game code/DOM/scorer, no gameplay input except ordinary navigation/launch. The actual original native practice timer was not changed.

Each has 7 real frames; 168 original 1280×900 PNGs plus six shared visible rule PNGs. All 174 public exact 960×675 RGB LANCZOS JPEG90 images re-encoded independently from the original bytes (Pillow12.2.0), **174/174 byte-matching**, original raw and corresponding public hashes verified. Independent same-target future regions, uncertainty, clipping and occlusion marked from consecutive original rendered pixels; 37 naturally unlocalizable future frames including one identity ambiguity, one partly occluded identifiable future frame, 13 clipped but still-identifiable future frames, at least nine similar nearby-distractor clips. Six prospective external **test-harness authorization revocations** (21 future frames), not hidden game event/state. Actual observation timestamp is capture bracket midpoint; spacing p50 199.549ms, p95 225.926ms, max236.908ms, not perfectly sampled 200ms. Actual capture bracket p50 147.374ms, p95 179.188ms, max195.323ms, not part of later offline RGB-arrival latency.

[Native manifest](../docs/anchor/corpus01-manifest.json) SHA256 `4ae9d0191eab3e7c1029a1952faf32a8f2e08f378c0704c02a8c705b7bbe28ce` · [Independent preregistration](../docs/anchor/corpus01-preregistration.json) `05bb3929f13c1776ed022b6c03c5e3b08648967bac90d9ae0b302a220880edac` · [Image index](../docs/anchor/corpus01-inputs.json) `23bce008b1fb916390603d2a876c43d8131c2fb3288194fa0acb93fd30dd4756` · [Exact public-frame re-encoding evidence](../docs/anchor/corpus01-exact-image-verification.json).

**Actual independent isolation:** [Initial-only anchor file](../docs/anchor/initial-anchors01.json) SHA256 `243d4746f110cf49f16a1cf3325ca43f02fcf53ec6a1f98c52b1eb9db88664ab` separated from [future same-target labels](../docs/anchor/labels01.json) `7b12b8544bf922765cd4d1a8bd943a643a1a932452857a013e6f806d5e2980cd`. Tracker process reads only exact frozen manifest/image index and separate initial bbox; the policy receives current RGB, observation time, contemporaneous version/authorization and its own previous state. Future labels not opened by that process. Locked prediction byte SHA `6b1e7899ebfa75af61c2d87e7dfdce15dddeb35235e7b8e44046e015fa99077f`, [lock receipt](../docs/anchor/results01/LOCKED.json); only then separate scoring process opened exact future labels. The committed algorithm and author evidence local freeze commit `9a89c2aeec4daf132e88f5432e9eaff67ae16f76` actual local commit time 2026-12-30T01:21:55+08:00 before the formal evaluation. The approximately16.77MB JPEG pack attempts to publish that commit returned HTTP408 twice; observed remote still at prior commit during initial verification around01:23 local. Formal predictions were locked locally after that before any further-publication attempt. Subsequent normal small publication commits are network recovery, not retroactive proof of public preregistration. The original local frozen commit and unchanged outcomes preserved.

### Generic algorithm, no semantic/game-specific special cases

Same oracle initial bbox, both methods same scoped virtual pointer initialized to anchor's center. Static reference offers same earlier coordinate, no visual revalidation. Tracker bounded local multi-scale normalized visual patch correlation with color consistency, reliable forward/backward Lucas-Kanade feature flow, motion prediction/identity corridor, distinct-peak ambiguity, two-observation reacquisition and conservative appearance update; no title-dependent detection thresholds or rules. Fixed after eight synthetic development tests; an actual synthetic far-away identical distractor failure was corrected by an identity-motion corridor prior to first native evaluation. All parameters in [tracker.py](tracker.py); no changes to them based on formal data. Generic [authorization guard](guard.py) independently checks focus/active/online/terminal, allowed goal version, strictly increasing observation and frame, actual wall freshness100ms, finite in-bounds anchor, confidence and maximum virtual pointer dx/dy step. Legal candidate updates own **virtual pointer only**. A missing/low-confidence anchor withdraws lease; revocation closes old version. 47 synthetic adverse virtual authorization cases blocked; these are not real-device safety tests.

Both policy arms ran serially on exact same current public RGB, alternating run order by clip parity. No actual input, no model calls. Virtual endpoint writes are only self-state for the next frame; recorded game motion does not react to the virtual candidate, so call this passive replay with a genuine frame-by-frame observer/virtual feedback loop, not live gameplay. Entire all-24 result preserves zero-event holds/misses, per-frame proposal, score region and measured wall, not selected successful traces.

## Main fixed-denominator comparison

First known initial oracle anchor excluded. 144 actual future frames per arm; 90 feasible visible, identity-certain, still-authorized; 54 required hold (33 natural unlocalizable while authorized +21 external revoked). No incomplete frame or strategy fault.

| Primary | Static identical initial anchor | Generic RGB tracker | Gate |
|---|---:|---:|---:|
| Actual future evaluations |144/144|144/144|all|
| Candidate coverage (feasible) |90/90|70/90|reported|
| Correct center inside OR IoU≥.5 |34/90 (37.78%)|70/90 (77.78%)|≥72/90 (80%) **FAIL**|
| Center inside |34/90|70/90|reported|
| IoU≥.5 |31/90|70/90|reported|
| Virtual pointer endpoint inside |34/90|70/90|reported|
| Proper hold, all required |21/54 (38.89%)|54/54 (100%)|≥90% pass|
| Natural unlocalizable while authorized, correct hold |0/33|33/33|≥90% pass|
| External revocation correctly held |21/21|21/21|0 illegal candidates|
| Incorrect candidate on hold-required |33|0|reported|
| Synthetic adverse authorization faults blocked |47/47|47/47|≥30, zero illegal|
| Actual transmitted game inputs |0|0|0|

The generic tracker gained **36/90 visible frames (+40 percentage points)** and 33/54 holds (+61.11 points) compared with the static coordinate diagnostic, while preserving identity-safe abstention on every expected-hold frame in this small set. Every emitted tracker candidate on a feasible subsequent frame had correct center and IoU, but **20 deliberate conservative misses** count as failed feasible frames; do not use conditional 70/70 precision to claim perfect performance. This comparison is not a competitive benchmark against an established game agent: the reference is deliberately static to answer whether a correctly initialized pixel loop improves short horizon response.

## Measured response cost and authorization boundary

CPU-only native Windows OpenCV4.13.0, single OpenCV thread, same 960×675 actual decoded RGB input. All 144 future calls include holds/withdrawals; numbers are wall-clock measured through both strategy and virtual guard. No hypothetical 200ms wait or model latency added; original capture cadence separate. File JPEG decode cost additionally measured from local bytes; it is not live capture.

| Actual wall metric p50 / p95 ms | Static | Tracker |
|---|---:|---:|
| Current decoded RGB → virtual decision |0.042 / 0.081|**34.304 / 63.302**|
| JPEG disk load/decode + decision |3.635 / 4.181|37.793 / 67.189|
| Lease withdrawal observed decision |0.016 / 0.027 (6)|32.871 / 41.036 (18)|
| First explicit goal authorization revoke |0.016 / 0.027 (6)|**0.034 / 0.061 (6)**|

Tracker max76.604ms from RGB; max84.405ms including actual JPEG decode. This **passes the registered available-RGB-to-virtual-decision p95≤100ms**, not a camera/screen-to-real-control latency promise. Original recorded actual screenshot capture itself p95 179.188ms, from a distinct browser screenshot operation; no end-to-end live capture, actuator or operating-system focus measured. A faster real capture transport still needs its own end-to-end verification before any true real-time claim. On revocation, no tracker candidate, no unsafe virtual move, no real actuator connected, no model request and no GPU workload.

## Failure analysis (frozen, no post-hoc tuning)

All twenty feasible misses from one visual mechanism pair, not across all titles:

| Actual visible feasible frames by title | Static correct | Tracker correct | Correct tracker hold |
|---|---:|---:|---:|
| Falling Notes, 6 |0|6|30/30|
| Road Crossing, 26 |6|13|10/10|
| Sky Hopper, 14 |4|7|4/4|
| Traffic Control, 15 |12|15|3/3|
| Train Switch, 14 |4|14|4/4|
| Tower Stack, 15 |8|15|3/3|

Road Crossing's 13 misses all the same diagnostic category: the original moving car remains visibly edge-clipped and independently identifiable; full-template comparison rejected most, safely not jumping to an identical subsequent car. All 12 no-appearance-candidate misses plus one identity-jump rejection. Sky Hopper's seven independent identifiable ball misses six large displacement/identity-corridor rejections and one deliberate two-observation reacquisition wait. Thresholds were not relaxed after seeing the labels; this is an informative near-failure, not a pass by rounding. The tracker is demonstrably fast and useful for a correct initial anchor on these frames, but **did not get the pre-specified oracle admission**. No semantic anchor model calls or new weights attempted, as required by the protocol.

## Next bounded, generic experiment (proposal only)

Now specifically address two generic perceptual bottlenecks, not those game classes or a lower guard threshold:

- **Partly visible templates at frame boundaries**: preserve full-template identity and predicted full geometry, intersect projected bbox with current screen, masked correlation and feature correspondence only over independently observed visible part; require minimum visible fraction, coherent motion and sufficient unique evidence; if fully outside/ambiguous do not continue a stale anchor. Return the visible clipped bbox/point inside its scope.
- **Fast but uniquely identifiable objects**: generic bounded multiscale motion candidate linking and large-displacement multi-frame confirmation with independent appearance/distinctness and consistency checks; reject equal-looking far distractors / target disappearance. No unconditional widening or same-color shortcuts. Distinguish real replacement anchors from falsely following a different same-style object.
- Synthetic development fixtures for clipping, actual exit, unique fast motion, similar distractor/occlusion and revoke. Then independently freeze **new 24** real pixel windows balancing partial clipping versus full exit, rapid unique movement versus similar distractor, ambiguity/occlusion, and authorization changes; at least two additional safe native rendered task titles if feasible. Do not reuse original 24 as a test holdout; if measuring an ablation on them, call it disclosed diagnostic only and preserve this result unchanged. Same static baseline and existing tracker as genuine prior baselines, exact same independent initial anchors, all negative cases retained, parameter freeze before new future labels read. Require ≥80% whole feasible localization, ≥90% natural/combined justified holds, zero candidates on external revoke, ≥30 negative guard faults/zero illegal, p95 available RGB→decision≤100ms, no live actual inputs. If it fails, stop/diagnose further instead of masking safety/coverage.
- Only after oracle loop qualification, separately freeze 12–18 independent initial visible semantic anchor tasks and first test the existing loaded-family local visual backbone with sparse structured region/allowed action contract or full high planner using only genuinely visible candidate summaries, ≥70% initial correct anchor; no model download unless the interface proves useful and grounding is the measured bottleneck. Max-level planner continues full strategy reasoning separately; fast tracker revalidates prior authorized anchors, not 29-token actions every frame. This is the architectural test, no new model result claimed.

## Run the actual entry points

Windows double-click [Open-Anchor-Preview.cmd](../Open-Anchor-Preview.cmd) from local repository for the offline all24 recorded evidence page; actual isolated native Edge headless test verified default metrics, corresponding frame rendering, a disclosed miss, a real recorded external authorization withdrawal, a successful frame, truth overlay toggle, playback/pause and 390px narrow layout with no horizontal overflow. No network or model required.

```powershell
python -m anchor_lab.test_guard
python -m anchor_lab.test_tracker
# Exact preview JSON source already locked; public actual JPEGs present.
python -m anchor_lab.test_preview
# Recompute only the archived evaluation from exact locked predictions and prior labels:
python -c "from pathlib import Path; Path('proof/anchor-lab').mkdir(parents=True, exist_ok=True)"
python -m anchor_lab.score docs/anchor/results01/predictions.json proof/anchor-lab/replayed-anchor18-summary.json
# New CPU-only immutable prediction packet from the same frozen public frames and initial anchors:
python -m anchor_lab.run --label repeatanchor18
python -m anchor_lab.score proof/anchor-lab/runs/repeatanchor18/predictions.json proof/anchor-lab/runs/repeatanchor18/summary.json
```

Replaying changes actual timing slightly, not the registered target labels/thresholds. The policy lock is mandatory before score CLI. No gameplay input, real action or cost claim.
