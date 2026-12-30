# Lab 028 — actual concurrent persistent semantic service

**Development gate failed.** The fast ROI loop and an actual local GPU worker operated at the same time, but scheduling alone did not produce any timely current-instance semantic proof. This is an actual systems diagnostic, not a new held-out semantic accuracy result or a native gameplay success. It preserves the Lab 026 open-vocabulary recognition result and Lab 027 exact-token-cache result without changing their formal labels, TTLs or thresholds.

## Reproduce and inspect

- [Locked protocol](PROTOCOL_SERVICE28.md), [frozen matrix](../docs/anchor/service28-dev-plan.json), original local freeze commit `d6b7219803e705d754c9f5ea8957d5fea32553a5`.
- [Per-run audit and hashes](../docs/anchor/service28-results/summary.json) SHA256 `eb8b3881d6c72b725863e7b0e60cf56616772880cbfa3169f2c589c567e56809`.
- [All measured components and dispositions](../docs/anchor/service28-results/components.json) SHA256 `b2613333ff6d98c14267ae3a6c78c3fb5e02b134f03e557b8592537ff6cccd55`.
- [Synthetic safety results](../docs/anchor/service28-results/faults.json): 55/55; SHA256 `179a9b9b4ff6089a8476c96cce964cdfc7ab651a5235d2f74d914548778487e2`.
- [Recorded stop](../docs/anchor/service28-results/stop.json). Twenty-one complete and one incomplete raw `run.json` artifacts retained beside the summary; two not-run entries remain explicit.
- Double-click [Open-Service28-Preview.cmd](../Open-Service28-Preview.cmd), or open [service28-preview.html](../service28-preview.html) in a browser. It presents the actual time series for every planned independent run, the exact earlier semantic image and actual current ROI image, and a real synchronized forward/CPU overlap example. [Recorded preview screenshot](../docs/anchor/service28-results/actual-overlap.png). This is an offline replay/inspection UI, not a live agent.

## Scope and outcome

We used **all thirteen** of the previously disclosed native corpus06 clips having a valid supplied initial point and one of the four already fixed visible-class vocabularies. The three road-crossing clips lacked a frozen OmDet class scope and were excluded before running, not after seeing outcomes. Same old disclosed initial point, RGB source packets and original high-frequency receipt timing; exact JPEG and decoded color integrity verified. No Lab 026 formal examples were used to tune this service. No future formal capture or evaluation was acquired or opened.

The predeclared matrix crossed same-process thread and actual Windows spawned-process transport with 2/4/8Hz semantic events and one/two worker torch threads, two independently shuffled repeats. Both transports use one persistent actual FP32 OmDet-Turbo GPU model, exact cached CPU preprocessing, fixed official NMS and class selector, independently wall-paced source with bounded latest/checkpoint handoff, single in-flight semantic request, fixed original 100ms TTL. Process-local thread budgets only; no system/other process changes. Every tick, dropped source frame, geometry and guard result is logged. The ROI track used the old disclosed **oracle** geometry solely as a diagnostic ongoing track, including possible task-forbidden instances. Neither it nor the semantic result sent native input. Semantic results never supplied action authority.

21 completed runs of the 24 planned, all thirteen epochs each, 649.3s actual wall-paced replay (569.1s authorized source time). A subsequent process worker initialization raised HfHubHTTPError inside the local-loading path; the independent run caught RuntimeError and stopped before any source epoch. Remaining two predeclared runs not executed after this stop. This is an observed error category, not evidence that the model checkpoint verification failed or that a specific networking cause is known. A failed initialization's `workerStopped:false` is retained; this is not evidence of an orphan process. No resource guard trigger occurred, and the single-device GPU was at 1% utilization and 349 MiB device-used memory after the entire orchestration stopped. No repeat to replace the failed run.

| Metric (measured completed runs) | Result |
|---|---:|
| Eligible planned semantic events | 2,765 |
| Actual submitted events / reported model forwards | 2,093 |
| Additional actual warmup forwards | 84 |
| Timely current verified **HOLD** (no current proof) / eligible | 1,051/2,765 (38.0%) |
| Current technical geometry+identity proofs | **0** |
| Source packets consumed / delivered | 63,870/65,016 (1,146 dropped) |
| Real distinct consumer minimum per clip | 38.69Hz or higher (each run >20Hz) |
| Active ROI attempts overlapping real synchronized GPU forward | 4,654/26,424 |
| All submitted service p50 / p95, receipt to disposition | 98.412 / 192.545ms |
| Active ROI end-to-end p50 / p95, receipt to guarded virtual result | 6.570 / 18.626ms |
| Per-run active ROI p95 <=10ms | 8/21 |
| Previously disclosed oracle ROI checkpoint localization | 878/1,344 (65.3%); 6/21 runs >=80% |
| Previously disclosed natural HOLD / external-revoke HOLD | 1,281/1,281 and 378/378 |
| Independent post-lock full-record retired, superseded, expired, revoked, rebound or invalid virtual proposals/proofs | 0 |
| Equivalent actual warmup outputs against first worker | 21/21 complete runs; 4 samples per run |
| Same actual source event outputs matching earlier recorded comparison | 1,892/1,892 |
| Actual native/game inputs / API calls | 0 / 0 |
| Both-repeat eligible cells satisfying all preregistered gates | **0/12** |

The timings pool actual repeated events, not independent task successes. Matched-output comparisons use the predeclared compatibility tolerance (class match, IoU >=.98, score difference <=.01), not a claim of bitwise equality for all event outputs. Warmup matches used exact source hashes. No new inference server, new model data, remote LLM, cost-bearing action or test-set threshold tuning occurred; local electricity is not priced here.

## Every independent run

Timely = valid current safe HOLD or proof per eligible due tick, never simply a completed GPU forward; all timely completions were HOLD. Latencies are ms. ROI localization is the previous disclosed independent annotations after raw results were locked. Missing run rows have no measured denominator; they cannot pass.

| Run | Status | Timely/eligible | Service p95 | Active ROI p95 | Real overlap frames | Old ROI checkpoint correct |
|---|---|---:|---:|---:|---:|---:|
| r0-00-thread-2hz-t1 | completed | 32/59 | 138.974 | 7.983 | 144 | 54/64 |
| r0-01-thread-8hz-t2 | completed | 123/222 | 133.873 | 15.14 | 386 | 46/64 |
| r0-02-process-8hz-t2 | completed | 108/222 | 163.719 | 17.124 | 321 | 38/64 |
| r0-03-process-4hz-t2 | completed | 56/114 | 164.728 | 19.475 | 184 | 43/64 |
| r0-04-thread-4hz-t1 | completed | 21/114 | 245.875 | 23.226 | 191 | 25/64 |
| r0-05-thread-8hz-t1 | completed | 83/222 | 178.813 | 15.31 | 431 | 43/64 |
| r0-06-process-2hz-t2 | completed | 37/59 | 119.925 | 6.933 | 105 | 53/64 |
| r0-07-process-8hz-t1 | completed | 57/222 | 199.822 | 22.811 | 247 | 29/64 |
| r0-08-thread-2hz-t2 | completed | 33/59 | 177.238 | 14.044 | 173 | 47/64 |
| r0-09-thread-4hz-t2 | completed | 38/114 | 180.222 | 20.948 | 223 | 36/64 |
| r0-10-process-2hz-t1 | completed | 31/59 | 141.896 | 8.089 | 122 | 52/64 |
| r0-11-process-4hz-t1 | completed | 68/114 | 129.403 | 8.745 | 191 | 53/64 |
| r1-00-process-4hz-t2 | completed | 73/114 | 122.832 | 8.577 | 196 | 50/64 |
| r1-01-thread-2hz-t2 | completed | 31/59 | 149.199 | 9.886 | 150 | 50/64 |
| r1-02-thread-4hz-t2 | completed | 56/114 | 158.207 | 17.033 | 252 | 43/64 |
| r1-03-thread-2hz-t1 | completed | 32/59 | 149.025 | 7.997 | 161 | 55/64 |
| r1-04-thread-4hz-t1 | completed | 66/114 | 134.967 | 8.137 | 263 | 55/64 |
| r1-05-thread-8hz-t2 | completed | 56/222 | 238.368 | 20.681 | 348 | 31/64 |
| r1-06-process-8hz-t1 | completed | 2/222 | 236.943 | 24.888 | 105 | 4/64 |
| r1-07-thread-8hz-t1 | completed | 35/222 | 217.244 | 21.965 | 366 | 38/64 |
| r1-08-process-2hz-t2 | completed | 13/59 | 194.48 | 21.89 | 95 | 33/64 |
| r1-09-process-2hz-t1 | incomplete | — | — | — | 0 | — |
| r1-10-process-8hz-t2 | missing_run | — | — | — | — | — |
| r1-11-process-4hz-t1 | missing_run | — | — | — | — | — |

The low-load thread/2Hz/one-thread repeats gave approximately 8.0ms ROI p95 and 144/161 actual active ROI intersections with the model's synchronized forward. They did not make the semantic loop satisfy the 100ms deadline: 138.974ms and 149.025ms service p95; 32/59 timely HOLD on each, no proof. Processes did not uniformly outperform threads, and rates/tail varied markedly even within repeats. The matrix was shuffled, but varying source events and actual host load mean comparisons are descriptive, not causal rankings of transports or thread settings.

## Why concurrency did not solve identity admission

| Actual component, all reported worker event forwards unless specified | p50 (ms) | p95 (ms) |
|---|---:|---:|
| Request queue + input transport | 0.095 | 0.497 |
| JPEG decode | 2.403 | 4.861 |
| Exact cached CPU pixel preprocessing | 20.258 | 46.228 |
| Transfer (wall) | 0.931 | 1.508 |
| Synchronized actual forward wall | 40.340 | 87.216 |
| CUDA forward event | 40.252 | 87.134 |
| Readback | 0.304 | 0.722 |
| Official CPU NMS + selector | 0.919 | 2.129 |
| Source geometry (conditioned on all 861 attempts) | 34.319 | 77.817 |
| Full actual worker service | 82.597 | 178.589 |
| Result return transport + main polling | 6.825 | 13.409 |
| Current verification, where entered (1,144 jobs) | 0.012 | 8.224 |

Percentiles are measured separately, not additive. Many jobs completed a quick empty HOLD; the worker generated 2,286 raw selected candidates, 1,363 below the already fixed .50 identity-bind score threshold, 127 with no agreeing source geometry, 796 with actual source geometry (755 jobs). Of those 755 jobs, only 176 actually returned within 100ms (with post-inference geometry already computed); not one established a valid current-instance continuity proof. The source-to-reply p95 conditional on available geometry was 213.484ms. Explicit proof-denial reasons include 17 actual continuity/current-instance deadline, 90 continuity/ROI deadline with no current visual proposal, 44 current foreground certificate deadline, 5 indistinct/incomplete instances, 3 class-context changes. These are candidate-level denials after other guards; not 159 independent user tasks. Crossing the original TTL or later frame receipt never granted a stale proof.

All job dispositions: 1,051 timely current HOLD, 855 original semantic TTL expired, 78 superseded during current proof, 42 external revoke/version change, 52 prior epoch results discarded, 15 TTL during proof. Eligible due not submitted: 494 superseded before submission, 178 single-in-flight busy. The further 364 planned post-revoke ticks were explicitly ineligible. No retries, selective deletion or fake interpolation.

The resource sampler collected 2,070 real aggregate samples. Max GPU 80C (predeclared stop at 86C), max device RAM used 1.608 GB, actual model worker CUDA allocation peak 610,996,224 bytes. Cold worker startup p50/p95 16.7/25.6 seconds across the completed runs; excluded from active-loop timing, not from recorded total wall time. The 4,654 ROI/forward overlaps are measured as actual intersecting synchronized intervals, not time spent merely awaiting a queued future. ROI receipt-to-fast p95 while overlapping was 16.4ms vs 19.0ms without overlap, descriptive only. Active ROI computation itself p95 7.697ms; source decode and queue delay contributed to the end-to-end tail. The worker CPU/GPU compute, source geometry and current continuity burden dwarf IPC alone. Separate processes or extra worker threads did not fix the critical path.

## Safety tests and reproducibility

After all raw result hashes were locked, the independent scorer audited the old full retirement data and exact recorded source receipt deadlines, with no semantic authority from HOLD. 16 additional synthetic protocol faults covered wrong source hash/epoch/version, revoke, expired/future receipt, missing history, superseded source, protocol mismatch, and valid current empty/HOLD; inherited 39 bind/guard synthetic tests also ran, total 55/55. Those synthetic cases are tests, not actual model events. Browser regression checks opened all 24 planned run selections in real local Edge, rendered actual source pairs, timeline, and 390px mobile layout, with network blocked and no native input.

With the pinned local approved weights/dependencies (see [Lab 026](RESULTS_OPEN_VOCAB01.md) and [Lab 027](RESULTS_RUNTIME27.md) for model provenance; native CUDA required), reproduce into a new empty result directory:

```powershell
python -m anchor_lab.orchestrate_service28 --root proof/anchor-lab/service28-reproduction --maxseconds 2300
python -m anchor_lab.score_service28 --root proof/anchor-lab/service28-reproduction --output proof/anchor-lab/service28-reproduction/summary.json
python -m anchor_lab.diagnose_service28 --root proof/anchor-lab/service28-reproduction --output proof/anchor-lab/service28-reproduction/components.json
python -m anchor_lab.test_service28 --output proof/anchor-lab/service28-reproduction/faults.json
python -m anchor_lab.test_service28_preview
```

All twenty-one complete runs failed the registered timely service, <=100ms p95, effective timely Hz, and >=3 technical current proof gates. Therefore the longer confirmation and independent formal ONE/ALL windows were not opened. This cannot establish method superiority, real-time open-vocabulary reactivity, actual gameplay, or a Skydive benchmark win.

## Next technical hypothesis (not a result)

The next useful alternative would move **class-blind, explicitly unauthorized foreground geometry and provisional continuity before** rather than after semantic inference. For an actual new pixel event, create a bounded small geometric candidate with a negative-ring/background certificate, maintain a provisional same-instance ROI while the detector genuinely runs, then match a returned class box/negative evidence to its original source candidate and atomically promote only if continuously observed, fresh, current, correctly scoped, and within the original deadline. This would be a new architecture rather than another scheduling/threshold retry. It removes post-return history replay/point geometry from the critical path only if measured; it must not make provisional tracks into actions, remove competing-candidate checks, treat expired results as current, or presume all visible instances. Independent comparison with current phase under the same budget, actual current proof, held-out complete ONE/ALL scope, and no unsafe candidates remains required. In the present system, valid semantic recognition and sustained low-latency tracking of an already bound identity are distinct from a complete dynamic permission-and-action system.
