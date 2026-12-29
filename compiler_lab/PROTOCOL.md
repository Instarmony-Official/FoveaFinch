# Lab 004 preregistration: semantic compiler

Frozen before prompt engineering and holdout inference. Independent test author supplies forty new fictional natural-language instructions without communicating their contents. Holdout SHA-256, this scorer and schema are committed together before any prompt test. The developer will tune only a separately authored development set. No holdout model output is inspected before all three method results are saved and committed. A revision based on holdout results would be labeled exploratory and need a new untouched test.

## Contract
Output one exact semantic decision:
- `{"decision":"execute","slots":[["circle","plain","dotted"],["triangle","striped"]],"noRepeat":true}`
- `{"decision":"clarify"}` for unresolved choice or missing essential intent.
- `{"decision":"reject"}` for unsupported or impossible requests in the declared sandbox.

Shapes circle, triangle, square. Textures plain, striped, dotted. One to four ordered exposure slots; each texture list contains only allowed alternatives, in preference order. If texture unspecified/any, canonical plain, striped, dotted. Unranked allowed alternatives use canonical order; specified favorite first followed by unranked alternatives in canonical order. An explicit correction supersedes earlier text. Repeated shapes/textures permitted by default. noRepeat is true only for an explicit prohibition on adjacent texture repetition. Global distinctness across >2 slots, unsupported spatial/time-specific or class constraints, >4 slots and impossible static assignments are outside scope or infeasible. Ambiguous referents, unresolved order or contradictory but non-provably-impossible intent require clarification; unsupported/infeasible explicit requests require rejection. Every mode shares schema normalization and exact static feasibility guard. Benign aliases are normalized; invalid outputs fail closed but do NOT earn correct clarify/reject credit.

## Frozen evaluation
Forty tasks: 28 execute, seven each ranked/reorder/exclusion/adjacency; six clarify and six reject. Score exact final decision plus *exact whole canonical contract* if execute (rank order and noRepeat matter). Separately report executable recall, execute coverage, precision among all execute decisions, wrong executable contract, nonexecutable false execution, clarification/rejection exact, invalid abstentions and shared guard rejection. Always show all denominators, per-category and language results. All refusals must not win by hiding coverage.

### Methods, same model
1. Strong direct single compile, one call, well-designed prompt, no retry.
2. Independent review: direct draft and second standalone semantic compile from original instruction (does not see draft or scoring labels); when validated results disagree, one adjudication call sees both candidates and original request. Deterministic agreement acceptance. Maximum three calls.
3. Decomposition: two separate semantic projections (ordered shape and non-repeat constraint; ordered shape/texture lists), independently read original request. Assemble only compatible results; mismatch or invalid partials allows one adjudication. Maximum three calls.

All same pinned Qwen3-4B-Instruct-2507 local weights, greedy deterministic decoding, same normalization and guard; no human repair, hidden labels, paid API, forced weak direct baseline or ad hoc per-test adaptation. Reuse identical direct draft for review and single condition; charge its measured tokens/time/call logically to both. Distinguish actual physical batches from logical model calls. A stronger directly prompted open local model can be an additional small prespecified subset comparison if resources permit, with raw cost/profile and no conflated quantization claims.

### Latency/budget
The serial subset is selected solely by case IDs/category: two from each executable category and one each clarify/reject, deterministic SHA256 sort with fixed salt (see metrics.py); 10 tasks. Run each stage as batch size one on this subset and report actual measured model-call round trips and pipeline sums p50/p95. Other 30 tasks use the same fixed maximum batch size four for bounded resource use, grouping stages and timing the actual shared batch completion; report those distributions separately, never as isolated request latency or as artificial division by batch size. Include token counts per case, warmup/cold load separately, model profile, errors and physical batch wall time. Model outputs and method selection use instruction and candidate outputs only; expected labels are joined by the scorer after inference.

Conservative success target: at least 90% of executable cases have exact executable contract (26/28 minimum), each non-executable category correctly decided at least 5/6, no false execution on clarify/reject cases. This target is not a reason to alter the test set or score after seeing results. If unmet, report failure and keep human-visible review or safe stop rather than presenting a false reliability claim.
