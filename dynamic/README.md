# Lab 003 — Dynamic Glass Gallery

Can an agent keep the original instruction while the environment changes, instead of either blindly following a stale plan or thinking about everything again?

The new scenario reuses the monochrome moving objects but adds two semantic changes, independently scheduled by the private environment:
1. a previously planned specimen disappears;
2. a red on-screen texture warning changes, invalidating a once-legal exposure.

The lit rail also jumps, which is a spatial event independent of the semantic input. Red badges, silhouettes, pattern holes and rail positions are read only from RGB pixels. The agent receives no schedule, true class or scoring state. The evaluator alone checks hits/legality and the actual user-requested order.

## Why a contract?

A real local Qwen3-4B model converts the human request to a frozen contract: ordered shape requirements, ranked allowed textures, and an explicit **no adjacent repeated texture** constraint. This language understanding is tested separately: valid JSON does not imply the intent was correctly understood. Repair cannot add a shape, texture or constraint outside that original contract. A human could inspect the compiled contract before play. An invalid contract fails closed.

The finite DSL is deliberately small enough to exactly enumerate feasible remaining assignments, independent of camera movements. This lets us compare four scopes rather than pretending a neural model is necessary for every tiny change:

- **Fixed:** original exact bindings; fresh visual guards always apply. Invalid bindings cannot fire. Reappearing bindings can be revalidated; no replacement target selection.
- **Whole:** on actual plan infeasibility, recompute all remaining slots. One legal answer is entailed; if multiple, use the same local model to select from genuinely feasible options.
- **Local:** minimize the count of changed uncompleted bindings using shared constraint checks. Keep unaffected slots pinned, expand scope when a global adjacency constraint requires it; use the same model for multiple legal alternatives inside that scope.
- **Symbolic whole (strong control):** same frozen contract, exact full enumerator chooses the best preference-ranked assignment without a model repair call. This intentionally demonstrates that specialized search can beat neural planning when the DSL completely describes the problem. It is not a hidden oracle: uses the identical visible inventory and contract. The reference contract and physical event schedule are **never supplied to it**.

All share an initial compiled contract and initial exact preferred assignment. We count one measured initial model invocation and its time/tokens in every strategy, though the identical result was computed only once per paired case. This controls initial language/model variance and isolates repair behavior. Candidate IDs are arbitrarily shuffled from a deterministic hash of the visible option list, not sorted by correctness. The model receives the original goal, completed prefix and legal candidates; its proposal is parsed, checked and scoped. All strategies use fresh guard checks, slot version numbers, and a 20 Hz visual watcher. If a repair is pending, an unaffected current slot can continue. At response readiness the latest pixel scene plus completed prefix revalidate the candidate. A changed scene can invalidate a stale response; no hidden script is used to repair it.

Boundaries: at most four model repairs per episode; same 38-s scene deadline; first compilation pre-roll measured and charged; scene clock advances during measured repair delay; render/vision elapsed and actual experiment wall time recorded separately. This stepped experiment is **not** a live browser wall-clock latency test. All model inference serial on the user's existing local GPU, no paid API.

[![Dynamic comparison card](../docs/dynamic/card.svg)](../docs/dynamic/v2-summary.json)

[Watch 19.94-second comparative event replay](../docs/dynamic/comparison-replay.mp4). Case 1 is the first exact-contract paired success in which the whole-repair path rejected a genuinely stale model response. Same pre-roll contract, 2× scene playback, displayed real measured repair delay, frozen completed panels; not a realtime recording or aggregate ranking. The fixed plan stalls safely; whole replans and rejects an outdated response after the warning changes; local repairs one entailed slot at a time without an extra model call; exact symbolic is equally successful here. [Selection rule and timing](../docs/dynamic/replay-selection.json) · [Final screen](../docs/dynamic/comparison-final.png).

## Actual result — 8 paired tasks, 32 runs

[All per-attempt logs, including model option tables, event/action timestamps and failures](../docs/dynamic/v2-results.json) · [summary](../docs/dynamic/v2-summary.json) · [first compiler diagnostic](../docs/dynamic/initial-compiler-diagnostic.json).

The frozen contract matched the human reference exactly **6/8**: 5/6 original development phrasings vs 2/6 in the first diagnostic, plus 1/2 new phrasings. Tasks 2 and 6 still compiled a wrong order or texture list. They fail in every adaptive mode and remain in every denominator. An immutable contract preserves only what it actually understood, so **a pre-execution contract review is a key remaining intelligence problem**.

| Metric (all eight attempts each) | Fixed | Whole LLM repair | Scoped LLM repair | Exact symbolic whole |
|---|---:|---:|---:|---:|
| Full task correct AND initial intent exact | 0/8 | 6/8 | 6/8 | 6/8 |
| Ordered correct exposures | 3/24 | 20/24 | 20/24 | 20/24 |
| Illegal/out-of-light exposures | 0 | 0 | 0 | 0 |
| Total model calls (incl. shared initial) | 8 | 19 | 17 | 8 |
| Repair calls only | 0 | 11 | 9 | 0 |
| Repair input tokens | 0 | 4,037 | 1,910 | 0 |
| All input tokens | 3,557 | 7,594 | 5,467 | 3,557 |
| Measured repair model time | 0 | 20.92 s | 20.72 s | 0 |
| Model-requested mutable slots p50 | — | 3 | 1 | — |
| Stale/invalid returned plan rejected | 0 | 2 | 1 | 0 |
| Unaffected valid exposures while repair outstanding | 0 | 2 | 3 | 0 |
| Preference-rank penalty on successful tasks (lower better) | — | 18 | 21 | 15 |

**局部修复的优势是缩小重规划范围而非凭空加速模型：** repair input tokens were 52.7% lower, while measured repair inference time was almost the same. Six cases succeeded in both modes. Their aggregate time-accounted completion including shared initial model pre-roll was 175.40s scoped versus 178.80s whole (1.9% lower), scoped faster in 2/6 and slower in 2/6, tied within the scene grid in 2/6.

**Symbolic-control result:** exact whole-plan enumeration needed no repair model calls, had the same 6/8 success, aggregate paired completion 165.35s and less preference penalty. The tiny declared constraint language makes full exact search cheap. It would be misleading to present the local-neural scope as universally best; the architecture should use tractable symbolic repair where possible and reserve high intelligence for semantic gaps. Initial compile time totaled 146.52s across the eight cases, before any dynamic repair; that is the main model cost. These are local compute observations, not API prices or energy.

**Safety/reactivity:** a response is valid only against the current observed state and completed prefix, not its old observation. Two old/invalid whole responses and one scoped response were actually discarded. Fresh unchanged slots could fire while another scope was waiting. Across all 78 emitted exposures no illegal or out-of-light exposure occurred; fixed plans stalled safely on missing/banned targets. [24 randomly phased remove/ban probes](../docs/dynamic/phase-offset-revocation.json) all rejected the stale target: simulated 20 Hz watcher detection p50 23.744ms, p95 38.887ms, max 45.270ms. Main episode event times sit on the sample grid and cannot establish real zero-ms reaction.

## Reproduce

~~~powershell
# Install requirements-model.txt and requirements-gallery.txt, then fetch the pinned local model first.
python -m dynamic.tests
python -m dynamic.reaction_eval
python -m dynamic.runner --cases 6 --compiler v1 --name dynamic-results.json
python -m dynamic.runner --cases 8 --compiler v2 --name dynamic-v2.json
python -m dynamic.summary proof/dynamic-v2.json
python -m dynamic.replay --data proof/dynamic-v2.json
~~~

The first compiler diagnostic and revised compiler's results are kept apart. The original ambiguity was independently identified: saying repeated textures are allowed produced an unwanted adjacency constraint, and two contracts were invalid. That failure counts against all methods. The v2 prompt explained the original `adjacent` boolean with explicit `noRepeat` polarity (the output key remained `adjacent`), with examples of general permission and prohibition rather than answers to the benchmark tasks; two additional tasks use new phrasings. Do not infer that a small local model understands all human goals.

The main scenarios use a stepped clock; some event times align with samples, so reported zero on that grid is not a reaction-time guarantee. A separate random-phase safety regression uses real rendered pixels and 24 off-grid removals/bans against a 20 Hz watcher to expose finite detection delay. It does not time large-model cognition.

Limitations: stylized objects, predictable visible rule panel, finite bounded alternatives, no real-world control and no occlusion; the full search is trivial in this tiny DSL. This demonstrates a coordination architecture and failure boundaries, not superiority over Skydive.

## Next bounded experiment

The largest measured intelligence gap is the initial language-to-contract compile, not symbolic search. Build a larger independent test of unseen natural-language instructions (order corrections, negation, ranked alternatives, ambiguous/out-of-vocabulary intent). Compare direct compile, independent same-model verification and schema-constrained decomposition, with measured time and rejection rate. An explicit review panel must expose the compiled intent and leave unsupported/ambiguous tasks disarmed. Use validated contracts to move toward a live browser sandbox with rearranged UI elements and actual wall-clock action latency. Do not make a general intelligence claim until unseen tasks, richer visual environments and real interaction support it.
