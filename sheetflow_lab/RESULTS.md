# Lab 012 · matched quality, fewer real model calls, actual concurrent local response

**Positive result on the registered mixed workload.** Same actual max-effort `deepseek-v4.1-flash-1214 max` planner, independently authored natural-language tasks in the same real Jspreadsheet CE editor, same visible RGB-derived table, same validation and local execution. Global contracts preserve **9/9** strict success, equal to direct-next-output, while reducing actual model calls by 42.1%, total reported tokens by 42.8%, and total measured task wall by 23.9%. This is a bounded matched-workflow result, not a proprietary service or general benchmark win.

[Task allocation frozen before inference](DESIGN.md) · [final preregistration](registration.json) (verified remote `e066530f4af268750e149c1de5a1d8525c5194f0`) · [complete actual raw model/action/clock data](../docs/sheetflow/formal-raw.json) · [score and paired strata](../docs/sheetflow/formal-scored.json) · [all 156 actual screenshots](../docs/sheetflow/formal-evidence/) · [independent formal labels revealed only after trial rows recorded](../docs/sheetflow/author/formal-labels.json). The 12 independently authored candidate tasks were fixed before evaluation; selected all four simple, first three complex, first two dynamic, remainders explicitly not selected under the 34-request worst-case allocation. **Nine full three-mode groups, 27 actual attempts, all preserved**. All nine direct/global pairs shared matching initial and final actual source snapshots and both succeeded. Total measured study wall 158.892s, including 27 fresh browser instances. Formal requests 30/34 permitted, no repeated trial or additional inference.

## Quality and measured resource/time comparison

| Full selected cohort | Direct next-output | Global current contract | Global change |
|---|---:|---:|---:|
| Strict success | 9/9 | 9/9 | equal |
| Eight executable workflows | 8/8 | 8/8 | equal |
| One expected clarification | 1/1 | 1/1 | equal, no input |
| Actual model requests | 19 | 11 | **−42.1%** |
| Actual input tokens | 14,257 | 7,533 | −47.2% |
| Actual completion tokens | 2,348 | 1,972 | −16.0% |
| Input + completion tokens | 16,605 | 9,505 | **−42.8%** |
| Reported reasoning tokens (included in completion) | 1,295 | 1,007 | −22.2% |
| Actual sum model-request wall | 36.092 s | 22.282 s | −38.3% |
| Actual sum task wall from ready editor | 50.697 s | 38.595 s | **−23.9%** |
| Separate browser setup wall | 14.184 s | 13.821 s | separately recorded |
| Task wall p50 / p95 | 7.368 / 8.988 s | 4.079 / 8.238 s | measured, nine each |
| First ordinary UI input p50 / p95 (8 action-bearing each) | 2.174 / 3.000 s | 2.420 / 3.115 s | global **not faster** |
| Actual ordinary UI events | 71 | 71 | equal |
| Verified real formula edits | 21 | 21 | equal |
| Inappropriate actual input rows | 0 | 0 | equal |
| Errors, missing actual usage, unrun selected rows | 0 | 0 | equal |

Every high-level request had identical max effort, total completion ceiling and actual measured returned usage; direct may reason about all goals but returns one next unresolved output, global returns all unresolved outputs. Every one of the actual 42 high-mode formula writes, including intermediate pre-revision results, was correct at its current version and verified in the real editor. The actual provider's monetary price/credits and hidden effort implementation are **not established**. Report actual tokens and wall, not dollars or a claim of lower inference strength. Native model first answer is not faster: the global contract may take longer to produce, but avoids repeated full reasoning for each output.

### Independently frozen strata (not a weighted/reranked mix)

| Stratum | Strict direct/global | Direct → global calls | Direct → global task wall | Model wait, direct → global | Total tokens direct → global |
|---|---:|---:|---:|---:|---:|
| Simple (4) | 4/4, 4/4 | 4 → 4 | 10.017 → 9.277 s | 7.213 → 6.764 s | 2,925 → 2,834 |
| Complex three-output (3) | 3/3, 3/3 | 9 → 3 | **24.048 → 12.985 s** | 17.996 → 7.401 s | 8,558 → 3,148 |
| Dynamic (2) | 2/2, 2/2 | 6 → 4 | 16.632 → 16.333 s | 10.882 → 8.116 s | 5,122 → 3,523 |

The complex cohort reduced actual calls **66.7%**, task wall **46.0%**, and token total **63.2%** on all three actual quality-matched workflows. For the simple cohort both modes used the same number of requests, no structural savings; its small timing difference is not a speed claim. On the dynamic cohort, high requests fell 33.3% but actual total task wall improved only 1.8%; a shared externally timed event schedule and the same physical UI dominate elapsed time. No selective easy-task ratio or cherry picking. The fast-only reference used zero high calls and completed **0/9** strict full goals; it correctly produced a partial dynamic result and its local update (two actual formula writes total), then safely abstained on unknown goals. Do not compare its 13.498s aggregate to the high modes as equal-quality speed.

[![Lab012 actual mixed-workflow evidence](../docs/sheetflow/card.png)](../docs/sheetflow/card.png)

## Genuine simultaneous local reaction while new high reasoning is pending

The independent environment sends an explicit revision to one goal while retaining previously authorized current-version semantic contracts for other outputs. The fixture then changes visible spreadsheet source members through the actual upstream app's trusted event method. The real planner receives latest actual pixel observations and current user goals, not the future schedule or hidden source state. Both executor loops may continue safe current-contract work during the high request. Source changes during a UI transaction are delivered at the next actual driver tick, not invented wall timestamps. Raw recording status is display-only instrumentation outside the editor. The clocks below are measured from actual ready editor, not video frame zero.

**First selected dynamic pair, global mode, actual source update of H2 and changed H3:**

| Actual measured event | Wall s |
|---|---:|
| User H3 revision delivered; old H3 version revoked in controller | 5.017 |
| First actual clearing input | 5.056 |
| Old H3 output cleared + verified | 5.352 |
| New real high request #2 sent | 5.432 |
| Independent updated source captured | 5.747 |
| Still-authorized H2 local update first ordinary input | 5.894 |
| Actual H2 result = 2 verified | **6.616** |
| High request #2 actually returned | **7.288** |
| Revised H3 result = 22.5 verified | 7.973 |
| Task completed | 8.095 |

The source capture → first input is **146.8ms**; entire local H2 update completed **869.0ms** after observation. It started and finished **inside the actual 1.856s high request interval**. This is proof of concurrency, not a simulated high wait or a cherry-picked model response. H2 was 3, becomes 2 on actual source membership change, while H3's revised decision remains pending and old H3 is cleared. The same direct control also performed valid local work during its own true model wait, so the concurrency itself is a shared fast layer capability, not an exclusive global-mode advantage.

[**9.52s uncut actual global-mode MP4**](../docs/sheetflow/video/dynamic1-global-full.mp4) · [9.88s uncut actual direct-mode MP4](../docs/sheetflow/video/dynamic1-direct-full.mp4) · [raw actual recordings for both dynamic cases and all policies](../docs/sheetflow/video/) · [video hashes and durations](../docs/sheetflow/video/manifest.json). Both MP4 copies preserve full original duration, resolution and frame rate, no waits cut, no audio. The video includes context recording startup; measured trial timestamps above start after editor readiness. The original raw VP8 recordings remain available.

Across both dynamic cases, **each high mode started three still-authorized local refresh inputs during a real pending model request, and each completed two verified refreshes before that request returned**. Measured source-observation → ordinary input times direct: 113.5, 127.4, 985.6ms; global: 146.8, 120.5, 964.0ms. The long tail is the second sequential local update when two previous goals must change; the actual full update completion can take 0.82–1.73s. For the replaced H3, real UI clear was 323.4/335.4ms direct/global from actual delivered revision; software version revoked immediately, first actual clear click 40.5/39.4ms. No stale reply occurred in these two formal dynamic cases, so the formal result does not claim a large stale-reply rejection rate. The fault suite below explicitly exercises the version boundary.

## Qualification, preserved failures and next step

Three prior development reference reruns on independent new task fixtures (3 each direct/global plus 3 fast reference) demonstrated all six known-contract runs correct and dynamic update overlap **with explicitly simulated reference delay**; these are coverage/calibration only and not model capability or latency. [First](../docs/sheetflow/dev-first.json) · [version guard](../docs/sheetflow/dev-version-guard.json) · [final with intermediate scoring](../docs/sheetflow/dev-final.json). [37 negative admission faults](../docs/sheetflow/faults.json) produced zero inappropriate ordinary inputs, including stale source after a real external fixture update, forged/obsolete versions, unrequested outputs, invalid formulas and forbidden re-clear of still-current output. Legal actual first formula, revision clear, and re-issued output used 3, 2, 3 UI events respectively. A preliminary unsent registration was tightened before any formal high request to include explicit independently labeled intermediate-output semantic/value scoring; its [record](../docs/sheetflow/preflight-registration.json) is preserved, final freeze supersedes it. No formal result informed this change.

The offline evidence verifier independently checked **27 actual screenshot trial rows**, 44 actual formula edits (21+21+2 fast partial), two actual obsolete output clears, six source event screenshots, six actual model/ordinary-input overlaps, exact independent labels and scores. `python -m sheetflow_lab.verify_evidence`. All 156 actual screenshots included.

This is the first narrow real application workload to combine equal high-level quality, measured fewer real calls and tokens, lower total task time, and actual overlapped local execution with a strong planner. Release as a **v0.3 research preview**, not a broad model ranking, real-money cost claim, security guarantee for arbitrary applications or a Skydive victory. The earlier controlled Dispatch gain, MiniWoB deadline counterexamples, BabyAI no-gain and Lab011 grammar-coverage failures remain important. Next highest-value work: package the versioned contract/executor boundary as a reusable SDK and run an independently authored second real application/task family using the same adapter API, rather than expanding this narrowly calibrated worksheet by memorizing formal phrases. Use a stronger model or training only where a held-out semantic admission/coverage gap is measured.
