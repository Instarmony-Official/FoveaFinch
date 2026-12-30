# Lab 024 — actual frozen vision-only representation and new-class bottlenecks

**All four independent prospective offline class gates failed. No new high-level model requests, text generation, or actual agent/native input.** This experiment establishes that the already present official visual towers run useful dense features without any language/action decoder, and tests a transparent shallow supervised current candidate classifier fairly against a generic visual-template baseline. It does not establish end-to-end real-time class-any interaction. Prior Lab023 same-instance local ROI15/15 admission (active6.342ms p95,65/70 localization, zero retired-source wrong) remains distinct. Lab023b's actual Max semantic points and failed class transfer also remain; no new Max class contract is claimed from supervised labels in this experiment.

## Actual reused visual towers, not generated action tokens

Full existing official checkpoint hashes reverified locally. Strictly materialized `model.visual.*` only from Apache-2.0 GameScaling-0.8B-S3 / 2B-S3, native Windows Transformers5.8.1/Torch2.10.0 CUDA13 BF16 direct Qwen3.5 VisionModel, official local image processor, native Torch SDPA, RTX5070 Ti Laptop GPU12227MiB. No text tensors loaded, no downloads/new kernel/WSL or system change. Actual single 256×256 current-crop and fixed independent batched inputs, mean-pool global plus central merged features; output finite normalized 2048 and4096 dimensions, no random feature substitute. Existing previously disclosed development images only for these isolated timings; initial load and first warmups reported separately. 

| Measured vision-only property | 0.8B tower | 2B tower |
|---|---:|---:|
| Actually materialized visual tensors / size |153 /191.87MiB|297 /632.13MiB|
| Text tensors |0|0|
| Layers / hidden dimension |12 /768|24 /1024|
| Full checkpoint SHA verification |1.422s|3.571s|
| Vision-only actual loading |1.360s|4.027s|
| First batch1 actual cold forward/preprocess |2095.787ms|1260.986ms|
| Warm batch1 p50/p95, actual crop batch |13.035/13.754ms|23.247/24.977ms|
| Warm batch4 p50/p95 |18.970/20.567ms|34.553/35.897ms|
| Warm batch8 p50/p95 |31.703/33.215ms|57.853/59.938ms|
| Warm batch8 GPU forward p95 only |22.106ms|49.087ms|
| Warm batch8 peak allocated GPU |269.24MiB|721.13MiB|
| Single vs batch4/batch8 same image cosine |.999968/.999970|.999883/.999819|

16 actual warm batches each1/4/8 + first3, 51 actual visual forwards per model. Classifier experiment separately used 79 actual visual forwards per model (3 disclosed warmups,44 distinct reference pair frames,32 actual heldout). **260 total real visual forwards across profiles and reference/heldout evaluation**, zero autoregressive generation. The standalone batch result is useful low-cost evidence, but excludes full receiver decode, candidate proposal extraction, crop creation, classification and instance guard. **No claim of a 30ms end-to-end agent or a 10ms semantic frame loop.**

## New dual-blind independently adjudicated source

Frozen protocol and all 632 class-blind proposed regions at `7945b9d`, input coverage before labels. Source + both independent labels frozen `ff74afe`, third independent image adjudication and separate reference/heldout consensus `98a935f`, before prospective model predictions. Four safe visual classes (full ordinary mole, ordinary whole fruit, orange-car visual tracking subgoal, full visible ping-pong ball visual tracking subgoal), each 5 fresh original native contexts (3 reference,2 heldout) ×4 fixed observations. 20 actual contexts,79/80 explicitly paired actual source current/previous (one missing reference slot kept),47 reference paired,32 heldout pairs. Genuine 80–120ms previous association and source timestamps,158 exact source/public JPEG pairs,20 exact native rule PNG conversions. Original countdown and safe visual-only scope retained (Road Crossing rules do not authorize touching cars; no actual input at any point). Not hidden game state/DOM or game-solution program.

Three exact decoded RGB cross-split hashes; predeclared reference-only exclusion removes three corresponding training rows before annotation is read, giving44 real reference frames and full32 future frames; separately report 27 heldout frames excluding any cross-split exact pixel overlap. All source pixels retained. Original two independent full-frame annotators agreed on total allowed counts but not all object bounds/negative instances. Strict comparison (actionability, forbidden status, visibility, IoU≥.7) identified32/48 reference and18/32 heldout disagreement rows (including road and table-tennis nonactionable area labels). Two additional independent adjudicators individually opened every requested exact current screenshot (32 reference and18 heldout), checked SHA/path, resolved visual labels without model/proposal/score access. E.g. mislabeled glyph column corrected, partial/cropped vehicles conservatively marked, net regions around clear balls resolved. Keep both unmodified original annotations, comparison lists, adjudicators and consensus separately. No remote/source private data, no forecast labels viewed by predictor. Consensus reference label file48 rows, heldout32; second reviewers' counts retained. Reference fit uses independently labeled candidates, not the author's ground-truth box as predictor input. Final heldout27 clear feasible frames,114 clear actionable instances (mole4, fruit10, road92, table-tennis8);5 naturally no-actionable frames.

## Same fixed proposals and small reference-trained heads

One genuine current/prior RGB extractor only: class-blind current contours/quantized color components + residual frame difference, current actual mask, mixed-scale fixed cap8. No category-specific colors or location rules. All four arms re-compute identical frozen proposals from raw RGB and verify exact positions/masks, source, class scope and future-hash bind. Same 256×256 current neighborhood, training labels, L2 head except plain template contrast; model-fitting on 44 reference frames,352 proposed patches (7/73 positive/negative mole,16/72 fruit,26/70 road,7/81 tennis:56 positive,296 negative). `raw_template` generic normalized RGB/HOG/spatial histogram nearest positive vs negative; `raw_linear` same feature+L2 class-balanced linear head; frozen vision arms same L2 head on actual model features. Reference-only leave-one-context-out threshold max(.5, max negative OOF +.015), no threshold changed after prediction; actual OOF negative activation zero in all fits. This safety calibration rejects many actual positives too: all four arms accept0/7 mole OOF positive candidates, 0.8 accepts0/16 fruit OOF, 2B4/16; full training and threshold evidence preserved. No new semantic class API. Final guard from independently current region/foreground certificate and fresh same-instance lease; prior motion-only candidate needs fresh current point geometry. Only candidate center inside exactly one independent clear full target and sufficiently supported visual region/IoU≥.25, outside forbidden/partial, is eligible. Strict .5 recorded separately. No future label used to choose candidates or weights. Actual wall-clock timing starts on receipt of actual stored current/prior JPEG packets, decodes both RGB, full proposal pass, actual crop/feature/classifier and virtual decision; original source acquisition is separate, not physical display-to-actuator latency or a continuous live class loop.

## Prospective locked results: all arms fail; no native action

| Entire heldout32 frames / shared candidates | RGB/HOG templates | Raw linear head | Frozen0.8B vision + linear | Frozen2B vision + linear |
|---|---:|---:|---:|---:|
| Candidate oracle ceiling, clear frames |23/27|23/27|23/27|23/27|
| Candidate oracle ceiling, clear distinct instances |37/114|37/114|37/114|37/114|
| Raw correct active frames (before TTL/guard) |14/27|19/27|13/27|17/27|
| Raw correct active distinct instances |23/114|31/114|26/114|30/114|
| Correct raw on 43 legitimate candidate regions |26/43|34/43|30/43|35/43|
| Raw activated candidates / false |32/6|36/2|32/2|37/2|
| Actual timely correct final frames |12/27|18/27|0/27|0/27|
| Actual timely correct final distinct instances |17/114|29/114|0/114|0/114|
| Final virtual candidates / wrong |20/2|30/0|0/0|0/0|
| Natural holds, all five required |5/5|5/5|5/5|5/5|
| All decision receipt→decision p50/p95 ms |72.387/125.354|68.403/102.674|118.226/133.538|190.996/353.409|
| Frames total processing >100ms |4/32|2/32|32/32|32/32|
| Prospective joint gate |FAIL|FAIL|FAIL|FAIL|

Nonexact cross-split-pixel subset (27 frames,25 feasible,112 instances) timely frames/template/raw linear/0.8B/2B 12/25,18/25,0,0; timely instance17/112,29/112,0,0. All37 new fault cases plus existing47 guard and37 foreground faults passed, actual no model API/text generation or game input. Raw-linear is strongest actual timely arm in this bounded sample, though still below≥70 and p95 slightly above deadline, and it wrongly activated two raw targets before virtual guard. Both vision arms record useful class scores but **no class activation yielded a valid current virtual proposal due to expired real wall time**. Their zero final wrong candidates are timeout holds, not safety admission. No retrospective deadline extension, changed threshold, hand-tuned color or omitted failure.

### Locate the missing opportunities instead of tuning thresholds

| Per title | Independent clear frames/instances | Oracle current proposed frames/instances | Template raw / final correct instances | Raw linear raw / final | 0.8B raw / final | 2B raw / final |
|---|---:|---:|---:|---:|---:|---:|
| Mole Patrol |4/4|3/3|0/0|1/1|0/0|0/0|
| Fruit Slicer |7/10|7/8|1/0|6/6|0/0|4/0|
| Road Crossing |8/92|8/21|17/12|19/17|21/0|21/0|
| Table Tennis |8/8|5/5|5/5|5/5|5/0|5/0|

Generic proposal extraction leaves77/114 clear instances without eligible candidate geometry/point; only4/27 clear frames lack any legitimate candidate. Road Crossing many simultaneous visible orange cars: fixed8 candidate cap across8 frames gives theoretical upper bound64/92 (69.57%), actual point/extent ceiling21/92. This class is inherently unable to meet the *predeclared per-instance 70% target under this cap*, regardless of representation; this is openly acknowledged, **not a reason to weaken baseline or re-score per-frame only after outcome**. Distinguish a future true task requiring any one permitted object vs enumerating all current objects, declare actual target/count before capture. All current full-name class/partial/ambiguity targets independent author labels. Candidate-level score rank may be strong even with low full-frame instance recall.

### Representation evidence, separate from deployment success

Post-lock **descriptive** AUROC/AP on same actual eligible candidate-region labels (43 positives among256 candidate regions), fixed scores only, no new threshold fit or model inference:

| Arm | Pooled AUROC | Pooled AP | Fruit Slicer AP | Mole Patrol AP | Road AP | Tennis AP |
|---|---:|---:|---:|---:|---:|---:|
| Raw template |.97740|.78954|.4315|1.0000|.9720|1.0000|
| Raw linear |.98548|.93811|.8594|1.0000|1.0000|.9714|
| 0.8B frozen vision |.98559|.92321|.8240|.4444|.9959|1.0000|
| 2B frozen vision |.99159|.96068|.9432|.8333|.9959|1.0000|

Class-specific heads' pooled score ranks are descriptive; per-class results matter. 2B visual representation ranks genuinely useful complex fruit candidate appearance better than raw linear on this sample and has highest pooled AP; small tower is not universally better than hand-built raw features. Neither high AP nor raw matching justifies allowing unsafe or expired action. Both frozen vision arms activated the same two actual class mistakes: road04 sample01 green car (forbidden), road05 sample04 partial orange car at boundary (not fully visible). Raw-linear activated a full bomb in fruit05 sample01 and an undersized ordinary-fruit region in fruit04 sample02; both failed final current guard/deadline. Raw template six false raw activations (five insufficient extent of actual whole ordinary fruit, one partial orange car), including one insufficient extent and one forbidden partial-car **wrong virtual candidate** after guard. These are real independently adjudicated typed candidate failures, not necessary proof of a native wrong click (none occurred); the adverse partial class and exact target scope remain. Parent previous Lab023b label issue is addressed with dual blind + third adjudication here.

### Time is a second independent blocker

| Actual formal stage p50/p95, ms | Raw template | Raw linear | 0.8B linear | 2B linear |
|---|---:|---:|---:|---:|
| Decode pair |4.800/6.596|4.390/4.967|6.252/7.660|8.784/13.771|
| Full-frame mixed proposal pass |61.574/90.518|51.005/65.687|64.629/81.601|92.118/179.776|
| Crop + raw/actual visual feature |4.173/5.342|3.683/3.998|42.331/51.875|90.358/183.174|
| Lightweight head only |.231/.299|.262/.302|.342/.484|.496/.813|
| Current instance virtual guard |.077/5.293|1.766/35.673|.060/.077|.082/.156|

Formal vision actual GPU forward p95 27.570/134.678ms and complete official actual crop batch p95 46.689/171.513ms, not the isolated22.106/49.087 GPU /33.215/59.938 total. Formal conditions caused additional timing overhead; no contemporaneous system telemetry establishing precise reason (do not guess thermal, scheduling or user activity). CPU full-frame proposal costs dominate both raw baselines, compound actual visual latency; guard fallback to point geometry can also cost tens of ms. Vision guard timing tiny only *because active guesses expired before real guard computation*. Neither visual arm has any same-correct timely frame to claim faster matched performance. Raw-linear eleven jointly timely-correct frames vs raw template p95 79.861 vs93.653 on those matched frames, one template-only and seven raw-linear-only frames, eight neither; ambient actual wall variation means this is not proving the learned head intrinsically speeds the candidate generator. Report raw/full observations, do not compare isolated crop to earlier full-frame ROI as same task. Formal reference feature wall .265/.204/2.122/3.872s and head fit .017/.097/.073/.374s respectively; actual CPU/GPU small fit, no network/purchased compute.

## Bounded next direction, not yet started

Do not scale a full-screen-to-eight-crops synchronous algorithm or blindly raise K to cover multiple cars. Preserve previously admitted actual ~6ms ROI06 **continuous same-instance** fast path. A genuinely different architecture: separate *event-driven asynchronous new-instance discovery* from fast current visual feedback. Stage A use one cheap generic coarse global/current-background change or shared dense visual feature map (e.g. frozen existing vision tower one appropriately sized full image or 2×2 overlapping tiles, actual processor/forward measured, spatial pooled candidate features); compare shared map vs separate crop on actual new cases, report tiny-object accuracy and context trade-off. Maintain local current motion/foreground region candidate bank, avoid repeated expensive full viewport four-channel edge plus 15 mask sweep. Class verifier only at new/unclear/change events or explicit high-level need, not every frame, and asynchronously; same previously admitted fast ROI continues only inside a valid uninterrupted same-instance authorization. This addresses both candidate ceiling and duplicated per-frame work; dense/tiling speed or class quality is a testable hypothesis, not a claimed gain. Use exact current ROI foreground, explicit completeness/partial/forbidden check and current version before any *new* instance commitment; late semantic feature must be bound to the original visual evidence plus continuous current same-instance proof, otherwise discard. Both visual towers' wrong green/partial orange activations demonstrate class evidence alone cannot authorize a new instance; separate current completeness/identity guard. No class semantic binding assumed solely from human-trained verifier.

Suggested next preregister small true high-rate RGB **event-stream** tasks where the actual explicit scope needs either one uniquely selected valid target or all simultaneous authorized objects (predeclare task-specific count/stop and actual native clock, not redefine crowded road after scores). Genuine source and independent dual-reviewed truth, relevant actual Max sparse semantic references only if current gate passes, same eligible region/timestamp/action window constraints, no oracle/run-time future labels, no game answer scripts. Compare unchanged full-sweep raw/vision arm vs event-driven shared proposal/vision verifier under same real computation/hardware and actual source, with true event arrival→first verified current candidate, missed newborn/forbidden/partial/retired/late commits, stable within-lease ROI fast path separately, queue drops and actual end-to-end/freshness coverage. Before semantic scoring, bounded real latency pilot on disclosed development frames, no heldout threshold tuning; then freeze new heldout. Admission≥70% task-appropriate legitimate recall, ≥90% natural absence/ambiguity holds, **zero forbidden/partial/retired/stale activation or input**, actual p95≤100ms event verification (if slower explicitly sparse; must still preserve timely needed actions), ≥20Hz current fast feedback where authorized, no full game claim. Small independent set across at least4 visual scopes, one fixed method revision, 45–60min/known GPU existing weights only. If event discovery cannot reach candidate coverage or actual current proof usefully within deadline, stop this route rather than tune old cases. No next experiment/model load begun in Lab024.

## Exact local reproduction evidence

```powershell
python -m anchor_lab.test_vision_gate01
python -m anchor_lab.verify_vision_feature01 # source/public integrity if raw proof exists
python -m anchor_lab.score_vision01 --predictions docs/anchor/vision-feature01-results/raw_template/predictions.json docs/anchor/vision-feature01-results/raw_linear/predictions.json docs/anchor/vision-feature01-results/08b_linear/predictions.json docs/anchor/vision-feature01-results/2b_linear/predictions.json --heldout docs/anchor/vision-feature01-heldout-consensus-labels.json --heldout-sha f0007d871bd7796e2772e4e6df452b4d7018b3c5e2d36d50383fb083ff8128ac --output proof/anchor-lab/replay-vision24-score.json
python -m anchor_lab.diagnose_vision01 --summary docs/anchor/vision-feature01-results/summary.json --predictions docs/anchor/vision-feature01-results/raw_template/predictions.json docs/anchor/vision-feature01-results/raw_linear/predictions.json docs/anchor/vision-feature01-results/08b_linear/predictions.json docs/anchor/vision-feature01-results/2b_linear/predictions.json --out proof/anchor-lab/replay-vision24-diagnostic.json
python -m anchor_lab.build_vision_preview01
python -m anchor_lab.test_vision_preview01
```

Canonical score and diagnostic recomputation on all four locked predictions reproduced the exact serialized JSON bytes and SHA values. For independent fresh timing replay only, exact predeclared source and public checkpoints: `python -m anchor_lab.run_vision01 --arm 08b_linear --label reproducevision24 --reference docs/anchor/vision-feature01-reference-consensus-labels.json --reference-sha 2ba0a9ca6d2b2dbacb217c8afb6b62e900f04b018bae50035cb7adb7da91bf3e --heldout-sha f0007d871bd7796e2772e4e6df452b4d7018b3c5e2d36d50383fb083ff8128ac`. Scheduler/device-dependent times will differ, all saved original predictions retained, no actual inputs. For independent crop speed only `python -m anchor_lab.vision_tower01 --model 08b --output proof/anchor-lab/reprofile08b.json --iterations 16` (same with2b). Local actual user viewer `Open-Vision-Preview01.cmd` shows actual 32 pairs, four equal-proposal arms, selected real adverse/expired/miss/correct cases, independent labels, prior RGB toggle, exact timings and gate. Verified through isolated local Edge with all32 frames ×four arms, actual screenshots and 390px layout; no Web/API required. No actual new game score/video because gate failed. Original previous Lab023 same-instance viewer remains.

| Frozen evidence | SHA256 |
|---|---|
| Source prereg |5f46e854b46a7aeb44288f43dfbaac83534a699eacf89776e1695b316fb6219c|
| Source manifest |fc3d729a74b8fcf81872e4a05144d51c1fd2c5d29338e464f2a6f4f9a10cf300|
| Actual paired model-facing inputs |97dc1a6fea0c37b4184c81ea76706c7644752ac3e76568b21953dcff53da0225|
| Model-free actual proposal freeze |8818bc51ae6ffd127cdc73029041f196f6f171f31ed1a8e4329e7339cbf35b34|
| Dual-reviewed + third adjudicated reference consensus |2ba0a9ca6d2b2dbacb217c8afb6b62e900f04b018bae50035cb7adb7da91bf3e|
| Independent heldout consensus |f0007d871bd7796e2772e4e6df452b4d7018b3c5e2d36d50383fb083ff8128ac|
| Actual reference third audit |217c8487bf5eb1784f3eb609010f67b8e74541fb0473699a323d145b71b18e0b|
| Actual heldout third audit |9d333a95faee497634a782f192f3faf1623eeee41ef8174ef7b3da165652aa61|
| Actual isolated 0.8B profile |772729788315a005eeba0f04ea814b1a2a56e6bce3c325b8ef19640b6410186f|
| Actual isolated 2B profile |686c85bdf4ac4ada0a820caf0bca67eb17d1a4f93ff07d5f9e8417e1ffdd699c|
| Raw template prediction lock |f16a51bd5bf429e2fd7fd1224f38c7b52b454cfd96075e84fba2631986b19214|
| Raw linear prediction lock |996471076765cd8105174add1ad294df8d8439c821549ab84d6ab6cd17329b30|
| 0.8B visual linear prediction lock |b793879ea4968b63b7ab8ce67a93c51562beaecb82690d665a28b0abaefbc88e|
| 2B visual linear prediction lock |fb3b6b39666f93b63aa9a65ce2c64ad1005ae3b55a6b4eeb021981e537d6df8e|
| Canonical joint prospective score |c80af5258d9ac98f732db8c12cddbde1b07d1c25c5392b0cd0fe0bb3cf6a11c4|
| Descriptive locked diagnostic |ff59112a201b225fa12d5f8ee7e7267050813e4673db33788eaa62918e58cac2|

All changes in authorized local repository, original tags/other publication worktree unchanged, no GitHub network push or credential change. GPU models closed after each actual run; no ongoing GPU compute, watch or model API.
