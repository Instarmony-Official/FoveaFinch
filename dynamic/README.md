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

## Reproduce

~~~powershell
# Install requirements-model.txt and requirements-gallery.txt, then fetch the pinned local model first.
python -m dynamic.tests
python -m dynamic.reaction_eval
python -m dynamic.runner --cases 6 --compiler v1 --name dynamic-results.json
python -m dynamic.runner --cases 8 --compiler v2 --name dynamic-v2.json
python -m dynamic.summary proof/dynamic-v2.json
~~~

The first compiler diagnostic and revised compiler's results are kept apart. The original ambiguity was independently identified: saying repeated textures are allowed produced an unwanted adjacency constraint, and two contracts were invalid. That failure counts against all methods. The v2 contract field was renamed `noRepeat` to disambiguate polarity, with examples of general permission and prohibition rather than answers to the benchmark tasks; two additional tasks use new phrasings. Do not infer that a small local model understands all human goals.

The main scenarios use a stepped clock; some event times align with samples, so reported zero on that grid is not a reaction-time guarantee. A separate random-phase safety regression uses real rendered pixels and 24 off-grid removals/bans against a 20 Hz watcher to expose finite detection delay. It does not time large-model cognition.

Limitations: stylized objects, predictable visible rule panel, finite bounded alternatives, no real-world control and no occlusion; the full search is trivial in this tiny DSL. This demonstrates a coordination architecture and failure boundaries, not superiority over Skydive.
