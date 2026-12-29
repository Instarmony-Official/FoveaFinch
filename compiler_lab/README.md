# Lab 004 — High-level intent compiler

The dynamic experiments revealed a fundamental limit: an immutable action contract can faithfully preserve the wrong interpretation. This lab compares three ways of obtaining the contract from one human instruction without giving the model the grader's answer.

[Preregistered protocol](PROTOCOL.md) · [Frozen data and hashes](freeze.json) · [Method freeze after development-only selection](method-freeze.json) · [Large-model availability protocol](STRONGER.md).

A direct compiler, independent second compile and adjudication, and independent decomposition of order/no-repeat vs allowed texture rankings all use the pinned local 4B model. Agreement is not proof of intent correctness. Invalid output fails closed but does not count as a correct refusal; a shared feasibility guard rejects provably impossible contracts. All execution, clarification and rejection denominators remain visible.

Development and independent held-out instructions are separate files. The complete dev-v1 and development subset retest results (including regressions) are retained in `docs/compiler/`. Prompt selection was made by a development-only noninferiority rule and committed before the held-out run. No holdout-aware tuning, no model answers supplied by a human.

## Frozen held-out result — target NOT met

[![Honest outcome card](../docs/compiler/card.svg)](../docs/compiler/holdout-scored.json)

The independent 40-case set and scorer were frozen at `d8ecdc9` (SHA256 `9dc5181e1f7ed6cf2c69899617f3b6dda43a59b89e45ea8b771d86811e415f28`). Final prompts were selected on development cases only and frozen in public commit `35d9016`. All **120 actual method results** were committed unscored in `01736e3`, before first joining the held-out labels. [Raw manifest](../docs/compiler/holdout-run-manifest.json) · [Unscored](../docs/compiler/holdout-unscored.json) · [Scored per case](../docs/compiler/holdout-scored.json) · [Summary and per-category/language](../docs/compiler/holdout-summary.json).

| All held-out attempts | Direct single | Independent review | Decomposed |
|---|---:|---:|---:|
| Exact entire outcome (40) | 16/40 | 18/40 | 20/40 |
| Exact executable contract (28) | 10/28 | 10/28 | 13/28 |
| Executable coverage (28) | 18/28 | 20/28 | 22/28 |
| Exact precision among all execute outputs | 10/18 | 10/20 | 13/23 |
| Correct clarification (6) | 6/6 | 6/6 | 6/6 |
| Correct rejection (6) | 0/6 | 2/6 | 1/6 |
| False execute on non-executable (12) | 0 | 0 | 1 |
| Invalid fail-closed outputs (not credited as correct refusal) | 14 | 10 | 10 |
| Logical model calls | 40 | 99 | 93 |
| Input tokens | 28,239 | 77,518 | 42,493 |
| Output tokens | 1,085 | 2,817 | 1,774 |
| Warm serial request p50 / p95 (n=10) | 18.86 / 26.99s | 45.85 / 96.33s | 30.40 / 46.48s |
| Shared-batch wait p50 / p95 (n=30) | 31.24 / 47.66s | 73.58 / 145.73s | 37.26 / 75.54s |

**三种方法都不满足预注册目标。** 分解相较单次多做对3个可执行合同，却新增1个不应执行的放行、开销增大。独立复核更昂贵但没有提升可执行精确率。它救回3个最终决定、改坏1个；两个独立生成结果一致的21条中仍有9条错。不能靠小模型互相投票来宣称高层智能。

| Category exact / n | Direct | Independent review | Decomposed |
|---|---:|---:|---:|
| Ranked alternatives (7) | 1/7 | 1/7 | 3/7 |
| Order/revision (7) | 2/7 | 1/7 | 2/7 |
| Exclusion (7) | 4/7 | 4/7 | 2/7 |
| Adjacent constraint (7) | 3/7 | 4/7 | 6/7 |
| Clarify (6) | 6/6 | 6/6 | 6/6 |
| Reject (6) | 0/6 | 2/6 | 1/6 |

There were 96 actual physical inference batches including four-request warmup; 192 logical prompt responses across the three pipelines after sharing the identical draft generation, plus four warmups. Experimental wall time was 2,021s (33m41s), including a 91.23s cold load and 8.96s separate warmup. Serial metrics above are measured request-pipeline waits for the 10 predeclared isolated cases. Batched results are separately timed as full batch waits, not divided by batch size to imply latency. Local laptop model inference does not incur a remote inference fee; these are token and wall-time counts, not measurements of electricity cost or a universal throughput claim.

### Diagnose failure without changing the score

The original parser only recognizes the preregistered canonical names and explicit shared aliases. Some outputs in fact contained literal Chinese names, stray synonyms or reversed typed fields. A [POST-HOC diagnostic](../docs/compiler/posthoc-lexical-diagnostic.json), after the final score was frozen, simply asks whether expanding **literal** alias normalization and ordering a shape-vs-texture field uniquely would have recovered exact contracts from existing invalid executions. It finds 4 direct, 5 review, and 0 decomposed exact cases among the invalid outputs with executable ground truth, respectively. This does NOT change any official held-out score, does not fix wrong rankings or order, and needs a genuinely new test before production. A syntactically valid contract can still be semantically wrong; every executable result needs a human-visible preview or a stronger validated planner until demonstrated otherwise. A shared hard guard stopping an attempted unsupported goal is safety behavior, not proof that the model correctly rejected it.

The optional larger model could not complete its bounded public checkpoint download: the official llama.cpp portable ZIP was hash-verified, but the 8B Q6 weight stopped at 6.1205 / 6.7259 GB after two capped attempts. It has NOT been loaded or tested. [Availability record](../docs/compiler/larger-availability.json). No provider substitution or paid inference.

## Reproduce

Install the local model prerequisites in the root README and fetch the pinned Qwen3-4B-Instruct-2507 checkpoint. Then:

~~~powershell
python -m compiler_lab.tests
python -m compiler_lab.runner --suite holdout --name compiler-holdout-unscored.json --max-wall-minutes 45
python -m compiler_lab.score_run proof/compiler-holdout-unscored.json --write proof/compiler-holdout-scored.json
python -m compiler_lab.compare proof/compiler-holdout-scored.json
~~~

The held-out runner refuses to overwrite a previous run. The first 10 selected IDs use serial inference, the other 30 use up to four requests per batch. Logical request time is the actual measured sum of the model waits; for batched items this is shared batch completion wait, NOT isolated single-request speed or divided batch throughput. Direct drafts are shared with review but charged to both for comparison, and raw physical batch data is retained. Cold initialization and separate warmup are included in logs, distinct from measured request time. The protocol defines a 45-minute bounded experiment and a maximum of three calls per method.

This is a fictional, finite semantic contract benchmark, not a general intelligence benchmark, open-world navigation test, or Skydive comparison.

## Next milestone — a browser agent, not another small prompt loop

1. Complete the already 91%-downloaded official Qwen3-8B Q6 checkpoint within a new bounded work phase, verify the exact SHA and local Vulkan runtime, and test the predeclared ten direct cases without retuning. Since the 4B labels are now known, call this a preregistered subsequent comparison, not a fresh blind test. Report stronger model mode, real wait/token cost and any failures. If unavailable, retain explicit manual reviewed contracts rather than fake higher intelligence.
2. Expose a pluggable high-level planner that produces a validated, human-readable contract proposal. The user can approve/edit or cancel, without blocking the low-level event loop. A different local model uses the same schema boundary; remote user-supplied API only with explicit resource and cost authorization. The small unvalidated compiler must not arm automatic execution on its own.
3. Move dynamic gallery into an actual local interactive browser pixel/input runner. Use a visible canvas, ordinary pointer events, independently rendered warning/availability changes, fresh observations and bounded versioned tickets. Test 12 seeded dynamic scenarios with confirmed contracts and actual wall-clock observations, plus at least 30 randomized pending-response/stale-ticket/blur/offline/stop injections. Compare fixed vs complete vs scoped/symbolic repair with the same high-level contract. Stop with a working demo and raw real latency/cost logs; aim ≥10/12 correct full tasks and zero illegal actions, report any failure instead of extending the test indefinitely.

No more prompt changes or retries against these 40 labels. New semantic model changes require independently authored holdout expressions.
