# Lab 006 · Garden Dispatch — resource-aware local missions

A new task family distinct from photography. A fictional task board has eight shuffled cards, visible cost, value, category, availability and remaining energy. The operator spells out a mission (how many, resource reserve, allowed categories, required IDs, order, objective). A real local model proposes a typed contract; an explicit reviewer can approve/edit it. No automatic authorization of uncertain intent.

Open [index.html](index.html) locally to try the manually specified example without a GPU. Run `python -m dispatch_lab.serve --backend llama` from the repository root, and open **http://127.0.0.1:8793/**, for the actual optional local 8B proposal and direct-per-step mode. It uses the verified official GGUF/portable runtime from prior labs, no remote API or download during inference. The model is loaded lazily; Ctrl+C shuts down the owned runtime. The page accepts only in-page camera/board pointer events, not OS mouse or real web services. Escape, Stop, editing, blur/offline/hidden or deadline holds motion; reset reloads a new sandbox board.

## A less truncated model, on a genuinely new task set

Independent author froze twelve brand-new bilingual instructions plus eight-card fictional fixtures (8 executable, 2 clarify, 2 reject). [Freeze hashes & predeclared browser selection](freeze.json) · [protocol](PROTOCOL.md). The 8B runtime used 8,192 context and up to **4,096 output tokens including native thinking**, no forced truncation of the reasoning budget beyond that output limit. One request per instruction. The 4B non-thinking reference used the same direct prompt and new instructions, 128 output tokens, different runtime/quantization/thinking settings. No scoring or tuning before raw outputs were committed.

| All 12 new instructions | 8B Q6_K Vulkan thinking | 4B BF16 Transformers direct |
|---|---:|---:|
| Exact normalized final contract/outcome | **8/12** | 5/12 |
| Exact executable (of 8) | **6/8** | 2/8 |
| Executable coverage | 6/8 | 4/8 |
| Precision among predicted execute | 6/6 | 2/4 |
| Correct clarify / reject | 1/2 · 1/2 | 2/2 · 1/2 |
| Erroneous execute on non-executable | 0/4 | 0/4 |
| Logical model calls | 12 | 12 |
| Prompt / completion tokens | 7,178 / 13,889 | 7,178 / 338 |
| Request total elapsed | 275.41 s | 20.60 s |
| Latency p50 / p95 | 10.96 / 73.83 s | 2.05 / 2.19 s |
| Length exhaustion | 2/12 | 0/12 |

8B runtime initialization 5.56s and separate warmup 4.48s (full compile experiment 290.43s including verification/initialization); 4B initialization 50.73s and warmup 5.19s (76.53s total). This is positive evidence for the measured stronger-thinking configuration on this new small domain, **not a clean parameter-count comparison**. Four 8B outputs remained invalid, including two budget-limited outputs. The higher precision in executable output does not justify automatically arming a user task; 6/8 executable coverage and 2/4 correct non-executable outcomes are still insufficient. It also costs substantially more output tokens and wait time.

[All 8B raw generations](../docs/dispatch/8b-unscored.json) · [all 4B raw generations](../docs/dispatch/4b-unscored.json) · [scored comparison](../docs/dispatch/compiler-scored.json).

## Cross-task execution experiment

The separate [browser measurement supplement](BROWSER_PROTOCOL.md) predeclares six cases and their paired actual-model contracts. The same unmodified initial 8B output is attributed to both modes. Two of those six outputs were non-executable; they cannot start either mode and remain failures, not silently replaced.

- **Sparse / local finite search:** deterministic remaining assignment enumeration using only the painted board observations. It chooses a feasible objective-ranked suffix and repairs on visible changes, without a model every click. It is a transparent finite resource-scheduling skill, not a general-purpose model.
- **Direct / model per step:** the same full-budget 8B sees the same current pixel-derived fields and contract and reasons about each next card. The common verifier can block infeasible/stale choices; it does not choose a replacement for the direct model.
- Both use glyph-based pixel OCR, shuffled card positions, same shared constraints, 60Hz observation deadlines, 700ms visible cooldown, real browser clocks, independent fixture changes after first action, and strict version/freshness guards. The world owns the event schedule and grades actual clicks independently. No hidden fixture fields, future changes or evaluation labels enter the model or policy.
- Initial compiler latency/tokens are counted for both. A separate manual reference-contract run verifies lower-level execution only and is never included in model pipeline success. The complete results and actual uncut preselected D01 pair are provided below.

The initial **developer smoke** (separate synthetic board and manual contract) ran actual Chrome: 3/3 physical actions, cost 4, value 11, reserve 6, withdrawal and price change observed. [Developer smoke log](../docs/dispatch/developer-smoke.json). No claim of broader autonomy or superiority to Skydive; this detects a concrete tradeoff between high-level reasoning quality and per-action cost.

## Real comparison completed: equal tested quality with sparse decisions

**Both modes succeeded on exactly 4/6 preselected model pipelines.** Two shared initial 8B outputs reached the 4,096-token limit and could not arm any actions. Those two failures remain in all-six totals; their expected contracts were never substituted. On all four matched successful tasks, the specified primary objective score was identical between modes (maximum earned value or minimum energy spent), and all eight next-card choices in each mode were currently optimal according to the independent visible-state suffix evaluator. Alternative equally optimal choices sometimes changed secondary scores, e.g. D02 minimum energy was 3 in both modes while secondary value was 12 vs 13. All 16 admitted pointer events were legal under the independently expected contracts.

| Condition | Sparse / local finite search | Direct / full local 8B per step |
|---|---:|---:|
| Strict pipeline success (all 6) | 4/6 | 4/6 |
| All 6: common compile + step calls | 6 + 0 | 6 + 8 |
| All 6: input / output tokens | 3,598 / 10,078 | 7,394 / 24,206 |
| All 6: total compile + active wall time | **195.694 s** | 500.313 s |
| 4 quality-matched successes: calls | 4 | 12 |
| 4 quality-matched: input / output tokens | **2,390 / 1,886** | 6,186 / 16,014 |
| 4 quality-matched: compile + active wall time | **41.763 s** | 346.381 s |
| Ready → actual pointer input p50 / p95 | **21.45 / 43.2 ms** | 38.78 / 66.49 s |
| Frame age at actual authorized input p50 / p95 | 9.6 / 19.7 ms | 17.7 / 26.5 ms |
| Independently illegal / admitted inputs | 0/8 | 0/8 |

The matched tasks used **87.9% less total compile+active wall time**, **88.2% fewer output tokens**, and 66.7% fewer model invocations, while achieving the same observed primary objective. Including both initial failures still yields 60.9% less wall time and 58.4% fewer output tokens. A **hypothetical** price of $1/M input tokens and $4/M output tokens produces matched arithmetic of $0.009934 vs $0.070242, and all-six $0.043910 vs $0.104218. These are not actual service charges, hardware energy measurements, or prices for any provider. Actual paid inference was zero.

One shared **actual, unmodified initial 8B compile call per case** is attributed to both modes. The direct model was not constrained below its original 4,096 native output budget on any step; every additional step completed a real inference call. Cold initialization/warmup and actual human review are separate (the benchmark uses a test-harness confirmation faithfully preserving the actual typed proposal, not a measurement of human review latency). "Ready → input" includes model wait where appropriate, and is **not** inference latency or a claim of zero-delay response. The render/observation timestamps use the same animation-frame clock; the observed applied changes occurred in the same recorded frame (rounding tolerance 0.05ms in postprocessing), which does not imply zero wall computation. Frame age at input is measured separately.

A separate execution-only run with known reference contracts succeeded **8/8, all 19 admitted inputs lawful**. An additional **12/12** negative browser/transport checks passed: Escape, goal edit, injected blur, actual offline, delayed direct response after Stop, and intentionally infeasible direct suggestions. Stubs serve only negative tests, never model capability. No failure case retried with a corrected high-level answer.

[All actual paired browser trial logs](../docs/dispatch/browser-runs.json) · [all actual direct request raw output](../docs/dispatch/direct-requests.json) · [scored pipeline and matched pairs](../docs/dispatch/browser-scored.json) · [separate all eight reference runs](../docs/dispatch/reference-runs.json) · [negative safety logs](../docs/dispatch/safety.json) · [evidence card](../docs/dispatch/card.svg).

## Predetermined D01 example (not cherry-picked)

The predeclared first ID pair achieved the same primary goal: total value 24, three legal and currently-optimal actions per mode. Sparse spent 5 in-game energy and direct spent 6 (secondary metric; neither represents actual GPU energy). The same actual initial 8B compile took 5.830 s. Active execution took **1.428 s vs 170.675 s**, total incl common compile **7.258 s vs 176.505 s**, and output tokens **264 vs 7,982** (1 vs 4 model calls).

[Short normal-speed captioned comparison](../docs/dispatch/D01-highlights.mp4) · [uncut sparse browser recording](../docs/dispatch/D01-sparse-full.mp4) · [uncut direct browser recording, lower-bitrate public copy](../docs/dispatch/D01-direct-full.mp4). The direct original includes every wait (174.96 s), the sparse original 4.52 s. The original full direct video is also retained separately locally. These recordings begin with the test harness showing the already-measured actual common contract, not the initial compile itself; the compile time is counted in the table. The short clip explicitly labels the cut wait and uses original playback speed. [Edit list](../docs/dispatch/D01-edit.json).

## Reproduce

~~~powershell
# With verified official local GGUF and existing Python/browser runtime:
python -m dispatch_lab.compile_run --backend 8b
# Optional 4B reference (both raw runs were frozen before scoring).
python -m dispatch_lab.compile_run --backend 4b
python -m dispatch_lab.score_compile
# Developer board and known-reference tests, no model used:
python -m dispatch_lab.browser_eval dev
python -m dispatch_lab.browser_eval reference
python -m dispatch_lab.safety
# Paired actual 8B pipeline, bounded, with actual uncut footage:
python -m dispatch_lab.browser_eval compare
python -m dispatch_lab.score_browser
python -m dispatch_lab.paired_video
~~~

The holdout answers are now public; reproducing is not another independent blind test. The usable finite skill depends on this domain's visible glyph vocabulary and bounded resource/constraint structure. Neither the local solver nor the 8B language model is a general visual agent. The evidence establishes a testable coordination advantage **within these tasks**, not general-purpose intelligence, real-world dollar savings, or a Skydive head-to-head.

The direct-file user entry point and real JSON log download also passed: [entry-point evidence](../docs/dispatch/direct-file.json). Next: [proposed independent MiniWoB++ external validation](NEXT_EXTERNAL.md), not yet run.
