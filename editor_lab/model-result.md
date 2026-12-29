# Lab 010 — actual full-thinking model follow-up

**Negative result.** A correct plan demonstrably improves actual editor completion on this narrow domain, but our tested local 8B model did not produce an actionable answer. This is not a test of every strong model or a comparison to Skydive.

The [frozen targeted protocol](model-registration.json) registered two disclosed positive-oracle-margin cases, T03 and T07, before model inference. We ran the complete first pair in its registered order, then stopped under the preregistered complete-pair admission rule. Both modes received the same pixel-derived exact tile descriptor and the same typed actions, executor, native-thinking model/4096 completion budget, per-call 165s admission, fixed action/call ceilings and timeout. The full planner emits a bounded sequence; the direct planner can reason globally but emits only the next step.

| Task and strategy | Actual PNG success | Actual task wall* | Calls | Input tokens | Output tokens | Valid responses / inputs |
|---|---:|---:|---:|---:|---:|---:|
| T03 · direct | 0/1 | 224.359 s | 3 | 2,711 | 12,288 | 0 / 0 |
| T03 · whole | 0/1 | 236.636 s | 3 | 2,723 | 12,288 | 0 / 0 |
| T07 · whole | Not run | — | 0 | — | — | — |
| T07 · direct | Not run | — | 0 | — | — | — |

*Measured from initial actual observation to final screenshot, including real model waiting; browser setup was separately 5.687s/8.348s. Model request elapsed sums were 223.596s and 235.471s. Isolated local model load after artifact validation was 6.754s. Total study including verification, browser setup/teardown and runtime stop was 497.571s. The GPU server terminated normally.

All six requests consumed exactly 4096 output tokens, finished with `length`, produced thinking text but **zero final answer content**. No request returned a valid typed response. Neither mode issued any real task UI input or exported a file. Each stopped when insufficient episode budget remained to admit another full 165s model request. With the remaining study budget below the frozen 760s minimum for admitting a complete pair, we explicitly marked both T07 rows not run. No additional reruns or prompt tuning were performed. The planned sample was only half attempted; neither mode is ranked the winner, and there is no equal-quality speed or token reduction to claim.

**Interpretation:** the oracle experiment establishes a global planning gap for an actual third-party editor. The independently authored exact visible-pixel search solved all eight cases without model inference; the model was asked to solve a problem better handled by a deterministic exact solver. Our 8B native-thinking setup, even with 4096 output tokens per call, also has an actionable-answer protocol failure: the thinking channel exhausted the shared completion budget and left no final JSON. This does not prove a larger model would fail or that trimming its thinking would help. It demonstrates a concrete boundary for this runtime, prompt, representation and resource budget.

Next, keep exact problems on deterministic verified solver paths. For truly open semantic goals, evaluate a stronger planner on new independently frozen tasks with an explicit separate answer reserve: preserve the full native thinking allocation, budget the final typed contract separately, record actual total tokens and wall time, and compare with identical model/budget direct control. Treat schema parsing as transport validation, not evidence that the plan is correct. Don't claim successful quality from a plan that was manually fixed, or force a model to rediscover simple exact search.

[Raw all four registered rows, including every actual response, usage and not-run reason](../docs/editor/model-raw.json) · [paired score](../docs/editor/model-scored.json) · [all actual screenshots](../docs/editor/model-evidence/) · [same executor's full oracle evidence](README.md). No paid inference or cloud GPU was used. Actual local electricity/energy was not measured.
