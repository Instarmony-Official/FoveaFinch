# Lab 029 — speculative current geometry before a real semantic result

**Stop this rapid new-identity admission route.** The new architecture genuinely removed source geometry from the detector's post-forward critical path and overlapped class-blind geometry with actual GPU inference. It produced **zero** timely current new-instance proofs in both complete, previously disclosed development runs. No new independent formal corpus or native input was attempted. Faster raw semantic service did not turn into reliable dynamic class/identity action. This is a systems result and negative development gate, not a task/game win.

## Evidence and how to inspect

- [Original preregistered protocol](PROTOCOL_SERVICE29.md) / [matrix](../docs/anchor/service29-dev-plan.json), SHA256 `76c44bd58cc01ec62945379e20c1aa366bbb56550012ee13751a60835d57f632`, local freeze `df975898577933cb23ccdf5db89d0fccb7df0a77`.
- [Original incomplete attempt, preserved verbatim](../docs/anchor/service29-results/p29-r0-06-process-2hz-t2/run.json), SHA256 `93fb461726c653b1aff5257c96c20afd144faf476f9d6280872316c7e3f1237b`, original second planned run not executed. A positional-argument bug in GeometryWorker.begin occurred before the first event job was submitted. Zero source epochs and zero event-model calls in this attempt; four real warmup model forwards completed before it, and the model and coordinator stopped normally. The original attempt ended under its preregistered stop rule. It remains a failed execution, not reclassified as passed.
- [Corrected wiring-only protocol](PROTOCOL_SERVICE29B.md), [new attempt plan](../docs/anchor/service29b-dev-plan.json) SHA256 `95d656cc79007fb4b6c5d5e5ac316bddcbeb691b7d7b632e475c8ccaede2274e`, freeze `d939d7f688b86003d959b99d588d1836bac94348`. The only behavior fix was supplying the four already-required arguments; the original data, actual model, algorithm, two source schedules, capacities, thresholds and gates are unchanged. Actual threaded synthetic wiring tests confirmed begin/observe and empty result/HOLD before the corrected attempts. The original failed artifact is not replaced.
- [Post-lock corrected run audit](../docs/anchor/service29-results/summary.json) SHA256 `c730ae90cf4084bdeed52f7095fd550494e1cfffcc763863c7b1c8165646e2dd` and [full actual raw-positive denominator audit](../docs/anchor/service29-results/all-positive-audit-detail.json) SHA256 `72994bb4310a96910eca419414cf29be703d11d23e7a962220d95a7223064e75`. The latter adds explicit original TTL disposition for all retrospective origin matches to the [first derived all-positive audit](../docs/anchor/service29-results/all-positive-audit.json). Both corrected raw runs and their source hashes, actual timers, candidate lineages and failed dispositions are retained. Prior truth was opened only after the run lock; these are previously disclosed developer clips, not unseen formal observations.
- Open [Open-Service29-Preview.cmd](../Open-Service29-Preview.cmd) or [service29-preview.html](../service29-preview.html) in a browser. Four original/corrected planned attempt selections including the failed/unrun entries, actual timing and real source/last-evidence frames, [actual preview screenshot](../docs/anchor/service29-results/actual-origin-denial.png). No live replay, no interpolated process or actuator; it is an offline output inspection dashboard.

## Local offline runtime blocker fixed

Lab028's transient `HfHubHTTPError` was reproducibly isolated to the installed Transformers legacy `consolidate_backbone_kwargs_to_config` calling `repo_exists(backbone)` when the pinned OmDet config names a local timm backbone and passes nonempty backbone kwargs, even though `local_files_only=True` was supplied. A strict offline initialization first raised `OfflineModeIsEnabled` before model inference. The fix is an ordinary explicit `TimmBackboneConfig` derived from the verified existing config (`swin_tiny_patch4_window7_224`, `out_indices=[1,2,3]`, `img_size=640`, `always_partition=True`, pretrained=False), using the upstream supported configuration path rather than a monkeypatch, download or system package change. All seven pinned local model/config files verified; no missing/unexpected/mismatched native state keys; original source processor, native FP32 mode, weights, raw thresholds and official NMS remain unchanged. Under `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` in the project subprocess, actual model+four warmup forwards succeeded with shut-down, startup 17,962.204ms. All four exact source outputs compared with the earlier actual worker had IoU1.0 and score difference0. [Actual offline smoke and compatibility](../docs/anchor/service29-results/offline-init-smoke.json). Across the two corrected actual paced runs, 102/102 overlapping actual source-frame output comparisons passed the predeclared class/box/score compatibility tolerance. Unmatched source frames are not output-equivalence tests.

## Architecture and fair development scope

All thirteen old disclosed corpus06 source clips having valid supplied initial point and one of the four existing fixed class tasks, both original Lab028 process/2Hz/t2 source orders. No new game state, DOM or implementation read. Same actual source replay timestamp schedule, single in-flight semantic job, same original 100ms lease/due denominator, same ROI06 bound oracle-point tracking and independent virtual scope check. The point is only an already-bound oracle geometry diagnostic; some old clips intentionally contain task-forbidden instances. It supplies **no semantic class/action authority** to the new worker.

New worker receives only RGB/current and previous actual consumed RGB, never title, task rule, semantic output, oracle point or future source. Downsampled current closed contours and color components form a bounded, scale-balanced class-blind shortlist of eight real masks; actual motion ranks but does not supply current identity mask. Existing ROI06 negative-ring/foreground completeness, same-instance geometry, observable <=55ms continuity, relative foreground/context and retirement thresholds maintained in two bounded project-only geometry threads. Each candidate is explicitly untrusted and never an action. Frozen originating mask/box, source hash and independent current lineage; no identity rebind. Simultaneously the same real OmDet worker performs raw detection only, without post-result point extraction. The independent proof coordinator accepts only the same originating-frame result pointing to a uniquely matching provisional lineage, source geometry frozen prior to actual result readiness, original .50 identity-bind threshold, forbidden source-class overlap veto, no duplicate assignment, current full distinct foreground and exact latest actually delivered source/version/receipt, original TTL and revoke. No partial detected set can be claimed complete; every raw positive (including omissions) remains in denominator. A safe current HOLD is **not** a correct semantic action. Diagnostic technical identity proofs would still need independent visible class review before any prospective gate, and no semantic virtual or native input is enabled here.

## Actual paired schedule results

| Metric | Old Lab028 repeat 0 | New corrected repeat 0 | Old Lab028 repeat 1 | New corrected repeat 1 |
|---|---:|---:|---:|---:|
| Eligible events | 59 | 59 | 59 | 59 |
| Actual event forwards | 56 | 56 | 46 | 57 |
| Timely current HOLD / eligible | 37/59 (62.7%) | **46/59 (78.0%)** | 13/59 (22.0%) | **47/59 (79.7%)** |
| Receipt-to-semantic-disposition p95 | 119.925ms | **105.369ms** | 194.480ms | **104.415ms** |
| Active bound ROI receipt-to-fast p95 | 6.933ms | 11.494ms | 21.890ms | 11.585ms |
| Actual active ROI/forward overlap frames | 105 | 136 | 95 | 133 |
| Current new-instance technical proofs | 0 | **0** | 0 | **0** |
| Old oracle checkpoint localization | 53/64 | 53/64 | 33/64 | 51/64 |
| Old oracle natural HOLD | 61/61 | 61/61 | 61/61 | 61/61 |

Two corrected runs processed 6,186/6,192 delivered actual source packets (six dropped) across 61.808s actual wall-paced source; each clip distinct consumption minimum >=46.37Hz. Actual active ROI/forward overlap 269 frames. 93/118 eligible due ticks timely current HOLD, 78.8%; 18 original TTL expiry, 2 external revoke/version discard, 5 due source superseded before submission. Twelve further planned post-revoke ticks ineligible; counted as such. Effective timely current HOLD rate 1.697 and 1.734Hz (>=1.6Hz effective gate), but the independent >=80% eligible event gate is not met; each repeat needed at least 48 timely. Pooled actual event submission 113, 113 model forwards, separate eight corrected warmup forwards, additional original failed attempt four warmups and the offline smoke four warmups. The direct offline initialization probes that raised prior to weights did not perform event-model forwards. No API calls, no native inputs, no new paid compute. Local cold start 17.647 and 18.030s for the corrected runs; not included in active-loop latency. Max sampled GPU temperature77C, peak actual Torch allocated bytes610,996,224; model/coordinator/provisional workers stopped normally both repeats.

Both repeats failed the registered timely-event fraction, <=100ms service p95, <=10ms active ROI p95 and >=3 actual current technical proof gates. Repeat 1 also missed old checkpoint localization (79.69% vs required80%). Zero old ROI invalid, retired, expired, superseded or revoke candidate violations by independent full recorded-receipt audit, and zero invalid new semantic proofs **because no new semantic proof was emitted**. Natural HOLD 122/122 and external revoke HOLD36/36 on existing disclosed old ROI checkpoints. The post-lock semantic source/current audit has zero proof rows, so no independent semantic-positive or forbidden-task accuracy claim is possible. No candidate can become an action in this test. These two old-source schedules are repeated development trials, not independent prospective game outcomes. Host load varied; the comparison is descriptive and does not isolate causal improvements or full-task efficiency.

## What was actually moved, and what still fails

| Pooled true measured component | p50 | p95 |
|---|---:|---:|
| Raw model CPU pixel preprocess | 17.620ms | 25.208ms |
| Synchronized CUDA event forward | 38.444ms | 50.357ms |
| Actual raw worker total service | 61.004ms | 78.744ms |
| Source receipt to raw model reply at coordinator | 70.482ms | 91.767ms |
| Actual source-conditioned geometry after model | disabled | disabled |
| Class-blind originating geometry initialization (parallel) | 28.424ms | 40.466ms |
| Provisional per-source snapshot processing, incl. initial snapshots | 16.185ms | 34.787ms |
| Current final verification when recorded | 0.046ms | 0.094ms |
| Full actual source receipt → disposition (not just model) | 74.861ms | 105.388ms |

All 113 actual jobs had a class-blind shortlist frozen before actual model result-ready time. 112 initial geometry intervals genuinely overlapped a synchronized GPU forward; 366 provisional snapshot processing intervals overlapped a real forward. This is real concurrent speculative preparation, not a stopwatch covering a pending future. Every job hit the bounded eight-mask shortlist: 904 masks, 702 passed initial complete distinct foreground check, 19,230 raw pre-cap regions (inflated by overlapping contours/colors; not unique objects). A class-blind miss is still a miss. The previous stage's source geometry p95 77.817ms was conditional on attempted *post-model* geometry, not apples-to-apples with all new class-blind mask initialization. New inference has source geometry disabled. Latest-current proof no longer invokes post-result point extraction or replay of all historical RGBs. Yet actual provisional snapshot processing consumes significant time relative to ~46–84 distinct source Hz, making the exact current agreement difficult before original TTL. Do not conflate raw detector reply speed, old bound ROI tracking speed and new semantic identity proof speed.

### Every actual raw positive row

113 event forwards returned 233 raw detections, of which 146 raw positive rows, 126 retained by the prior selector and 57 both selected and >=.50 bind threshold. The full 146-row final disposition ledger (not just the subset surviving to association):

| Actual final disposition | Raw positive rows |
|---|---:|
| Original class selector did not select | 20 |
| Below existing .50 binding confidence | 52 |
| Overlapping visible forbidden class evidence | 21 |
| Ambiguous originating candidate assignment | 4 |
| No agreement with originating shortlist | 8 |
| No final current association: original TTL expired | 39 |
| No final current association: external revoke/version | 2 |

To diagnose without opening new task labels, compare each returned actual raw row with the already frozen original candidate snapshot **after the run**. This source-only association yielded 17 unique geometric associations in 15 jobs. All 17 belonged to jobs whose actual final disposition was `origin_semantic_ttl_expired`. The source-only retrospective result does not certify the actual class, completeness, continuous current identity or timeliness. The actual event timeline for corrected repeat0/job12 is particularly informative: origin geometry frozen at36.04ms, raw detector reply at76.31ms, last observed provisional lineage evidence processed by88.62ms, actual denial at104.31ms. See the actual viewer source and last observed image. We cannot claim correct identity at actual deadline, all-instance coverage or a single semantic action from that pair. Raising candidate cap, lowering confidence, extending TTL, using stale class matches or replaying the same set to tune thresholds would obscure the failure.

## Reproduction and verification

With the same pinned local OmDet artifacts, project dependency and native CUDA available (see [model provenance](RESULTS_OPEN_VOCAB01.md)), run the corrected preregistered sequence into a fresh directory. It stops at the first incomplete run; retain every original run and raw hash. The original malformed wiring is preserved in its earlier freeze and is not a reproducible performance baseline.

```powershell
python -m anchor_lab.orchestrate_service29 --root proof/anchor-lab/service29-reproduction
python -m anchor_lab.score_service29 --root proof/anchor-lab/service29-reproduction --output proof/anchor-lab/service29-reproduction/summary.json
python -m anchor_lab.analyze_service29 --root proof/anchor-lab/service29-reproduction --output proof/anchor-lab/service29-reproduction/all-positive-audit-detail.json
python -m anchor_lab.test_service29 --output proof/anchor-lab/service29-reproduction/faults.json
python -m anchor_lab.test_service29_wiring --output proof/anchor-lab/service29-reproduction/wiring-tests.json
python -m anchor_lab.test_service29_preview
```

[77/77 synthetic protocol, association, lineage and inherited guard cases](../docs/anchor/service29-results/faults.json), [2/2 actual-thread synthetic begin/observe/empty-HOLD wiring checks](../docs/anchor/service29-results/wiring-tests.json). Synthetic fixtures ran zero GPU and native inputs and are not model successes. Actual local Edge test rendered all four original/corrected selections, actual paired source images and actual timing diagram, as well as responsive 390px layout with network blocked. The dashboard and raw data are available without invoking a model. No new formal dataset/actual gameplay attempt because neither corrected development repeat qualified.

## Stop this specific fast identity path; preserve broader product value

The Lab023 ROI06 previously demonstrated useful high-frequency control of an already bound visible identity; Lab021/022 established sparse semantic point/geometry separation; Lab026 improved independent static open-vocabulary coverage; Lab028 and Lab029 reveal why those components do not by themselves make reliable fast moving new-object semantic authorization. Do not run another threshold, candidate-cap, model-size, scheduling or stale-lease retry on these dynamic game tasks. Retain the real Lab012 strong-model and verified execution result as separate positive evidence, and shift the next research milestone toward a genuinely useful, different independent visual workflow rather than another same-route game variant.

One concrete next hypothesis: a pinned, offline, licensed third-party visual diagram/whiteboard editor in an isolated browser (e.g. evaluate official diagrams.net or Excalidraw installation if available). An independently authored natural-language workflow requiring semantic grouping, reordering and relationships among visible cards/nodes, with fixed anchors, ambiguity and mid-task scope change. Full high-model planning with no thinking reduction, screenshot/OCR and ordinary keyboard/pointer events only, shared generic visual hit-target/drag/undo and current pixel guard, no internal document/DOM access by agent. Baseline sees identical information and may produce the same bounded command blocks. Independent score of final visible document/semantics, actual wall time and rollback under changed scope; optional exported artifact only for post-hoc independent scoring. Deliver a useful editable diagram or image, rather than merely pulses of fast virtual movement. This future experiment is not yet implemented or scheduled; no extra downloads/API charges have been incurred here.
