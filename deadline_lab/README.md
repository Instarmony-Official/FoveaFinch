# Lab 008 · Deadline-aware local candidates

Lab 007 failed the original 10-second MiniWoB++ deadline in all eight trials because both synchronous-first modes waited 50–80s for the high-level model. This lab asks two different questions: can an explicitly authorized, unambiguous local action start quickly, and does a full-thinking asynchronous reviewer actually contribute before the task finishes? The pinned upstream task/evaluator/timer are unchanged. This is a bounded experiment, not a new production controller.

## Evidence and method boundaries

- [Official environment/version and attribution](../miniwob_lab/README.md); [immutable v0.1 research preview](../RESEARCH_PREVIEW.md).
- [Predeclared development gate](PROTOCOL.md); [fresh formal registration and hashes](registration.json). No task family name, seed, DOM, extracted fields, hidden answer, evaluator reward or future event enters the candidate interpreter, visual resolver or model.
- The four family names are used only by the local environment creator and experiment recorder. The fast interpreter is a transparent, narrowly supported **compositional grammar**, not AI language comprehension or a universal CUA. It parses the *whole* allowed explicit literal/label/ordinal/numeric instruction into typed tickets, rejects unsupported phrases and ambiguity, and checks all visible controls before acting. A final named button click is authorized only by the user's complete supported instruction; any prior ticket must have a verified postcondition. A typed input requires a uniquely anchored empty field, visibly evidenced focus and exact recognized literal; a slider uses confirmed pixel geometry/number, one observed key-induced movement and bounded reversible calibration, with numeric postcondition verification. No missing ticket is supplied by a human or guessed from the scoring environment.
- Every ordinary input is predicted by the local resolver, followed by **an actual new no-op screenshot** (not a cached observation or DOM lookup). Exact full RGB and utterance equality with the binding frame, current authorization ticket, valid deadline, lease version, bound click coordinate, focus ownership and maximum age are checked. Changed pixels hold/reobserve. Crop-cache keys are exact RGB/shape hashes; geometry/state is recomputed. Unknown/changed text gets local re-recognition or a full detector fallback. A full frame diff or late reply never becomes permission to input.
- The asynchronous B reviewer sees only utterance, pixel-derived words/control inventory and the proposed contract. It uses the same real pinned 8B, full native reasoning within 4,096 output / 8,192 context, one request per task. It can endorse the **exact** current user-authorized ticket or revoke/hold. It cannot issue coordinates, replace a rejected contract, expand scope or run arbitrary tools. A response on a changed frame, completed ticket, revised utterance, deadline, stopped run or closed dispatcher is rejected. Inference can continue after a task has ended; that time and tokens are charged separately, never reported as action speed.
- A uses the identical grammar, cache, resolver, guard, primitives and limits with no strong call. Both measured modes use the same loaded runtime environment, task layout/seed, original official timer and actual ordinary inputs; only B requests asynchronous full model review. No trial may quietly switch to manual/expected labels.

## Development: real timing profile and negative iterations

[4-family original adapter profile](../docs/deadline/profile.json) uses actual official sandbox RGB, seeds 101/202 only. Sixteen screenshot transports had median Selenium PNG transfer **33.48ms**, end-to-end official screenshot median **34.65ms**, PIL to RGB array median **0.1065ms**. Initial perception (OCR + geometry) per scene ranged roughly 198–688ms. The original formal Lab 007 relaxed sparse episode used 16.68s aggregate perception and 0.36–1.17s individual browser steps; this new profiling cannot reproduce that contention state.

A bounded [actual local 8B contention probe](../docs/deadline/contention.json) sampled the same development checkbox scene with no server, a loaded idle server, and one native full-thinking request active. Warm forced-uncached perception was roughly 264–324ms, JSON serialization ~0.06–0.09ms. The diagnostic request completed normally in 50.53s (45 input / 2,698 output tokens); no answer was used by any task. Four samples per condition are not sufficient to infer a causal GPU-contention claim. This shows transport, model wait, full OCR, local cache and actual actuation clocks need separate measurements.

The fixed development gate used four official families × seeds 701/702, eight complete rows per iteration, native 10-second timer. Two new task families (click-button and enter-text) represent additional control interfaces. Checkboxes and sliders include prior families but different development seeds. We retained every failed iteration. These are **already-seen development cases**, not generalization:

| Iteration | Full official raw success | Principal failures |
|--|--:|--|
| [v1](../docs/deadline/gate-v1.json) | 3/8 | Focus contour change, glyph OCR miss, unread slider numbers/slow progress |
| [v2](../docs/deadline/gate-v2.json) | 2/8 | Typed-value verification, recognition-only mode persisted into detector; three exceptions |
| [v3](../docs/deadline/gate-v3.json) | 5/8 | One browser startup error, numeric sign OCR miss; one slider timed out |
| [v4, frozen method](../docs/deadline/gate-v4.json) | **7/8** | One numeric slider held before any input; no substitute answer |

Final 7 successful task times: 0.835/0.479s button, 2.126/1.828s enter-text, 0.739/0.580s checkboxes, 3.946s form sequence. Remaining slider case held before inputs after about 0.515s. Twenty guarded ordinary inputs in the admitted development tasks, no ordinary input in the held case. The raw data show exact actual reward or nonterminal hold for each.

Final cache measurements (n=64 estimator calls including recognition-only crops, mixed observed workloads, not matched latency ablation):

| Observation mode | n | median elapsed ms | max ms |
|--|--:|--:|--:|
| Full RGB detection/geometry | 10 | 207.14 | 661.99 |
| Full fallback | 3 | 192.07 | 206.58 |
| Recomputed geometry / exact frame text reuse | 17 | 3.25 | 5.41 |
| Known chrome-only change, unchanged OCR labels | 5 | 3.60 | 4.14 |
| Exact recognition crop miss | 12 | 9.42 | 11.44 |
| Exact recognition crop hit | 11 | 0.01 | 0.02 |
| Dirty-row-band OCR | 6 | 732.27 | 1,089.42 |

The dirty-band detector was often **slower** than full-frame OCR; aggregate observer p95 was about 0.66s, not <400ms. Reusing exact text crops and geometry is the useful fast path, not merely shrinking a detector image. Target recognition-only checks are not a substitute for checking newly visible text/controls after changes.

[59 fault-injected mock-input sink cases](../docs/deadline/faults-v4.json), **zero forbidden ordinary inputs**, one actual positive sink control. These tests include changes in real-shaped pixels before input, malformed/unauthorized primitives, missing focus, cancelled/revised/expired leases, current veto within the fresh poll, late policy review, and unsupported whole-goal grammar. This is a deterministic unit/fault boundary test, not 59 actual browser episodes or evidence of unrestricted safety. The actual browser development gate independently exercised 20 authorized ordinary inputs. Both preregistered minimums (6/8 and ≥30 zero-forbidden fault cases) were satisfied before the new formal seeds were reset.

## Reproduction

Install the exact [Lab 007 project-local environment](../miniwob_lab/README.md). The original benchmark source remains unchanged; all four local task families use the original official timer, no relaxed mode. The model is optional unless running the contention/paired B experiment. Use distinct labels/output directories for reproductions; do not overwrite published artifacts.

~~~powershell
& .tools/miniwob-venv/Scripts/python.exe -m deadline_lab.profile
& .tools/miniwob-venv/Scripts/python.exe -m deadline_lab.contention
& .tools/miniwob-venv/Scripts/python.exe -m deadline_lab.faults
& .tools/miniwob-venv/Scripts/python.exe -m deadline_lab.gate --label reproduction
& .tools/miniwob-venv/Scripts/python.exe -m deadline_lab.formal --run reproduction
~~~

Registration is frozen in Git before formal results. Verification is automatic before run; it checks method, gate and fault file hashes. The new seeds are now disclosed in registration, must not be used to tune a later held-out result.


## Formal result: original timer, genuine fast-layer success, no reviewer benefit

The four new procedural seeds and model/adapter hashes were committed and pushed at `d88ea7513998fba8ed933f99e35bd852886ab21f` before the first formal reset. No prompt, parser, vision method or policy was changed after observing them. All eight planned rows completed the bounded study in **224.93s actual wall**, including runtime initialization (6.38s), all browser setup, inference and cleanup. On all four pairs, initial RGB hashes and authorized task utterances were exactly equal. The model runtime is optional for A in normal deployment; it was loaded for both modes during the comparison to avoid an obviously different runtime condition.

| New official task family/seed | A: fast direct | B: same fast + full-model async review |
|--|--|--|
| click-button / 753608195 | +1 raw, 0.792s | +1 raw, 0.369s |
| enter-text / 96766946 | -1 raw, 11.488s observed timeout; exact typed literal unverified | -1 raw, 11.185s observed timeout; freshness prevented typing |
| click-checkboxes-transfer / 679362566 (official test mode) | +1 raw, 3.710s | +1 raw, 1.314s |
| form-sequence / 1737044039 | nonterminal raw **null**, 11.985s observed budget exit after verifying slider; not success | -1 raw, 11.413s observed timeout; checkbox postcondition unverified |

Every task retained its official original 10s timer. Times after 10s include measured processing/terminal-poll delay and are not successful completion times. In the A form-sequence attempt, the last input was authorized at 9.811s; the step/vision wait took the harness beyond its bounded polling window without a terminal return. It is counted as failure, with raw/default reward **null**, not an imputed official reward. The original returned default rewards and terminal denominators are separately retained (A 3 recorded terminal outcomes, B 4); do not compare means as if the missing outcome were recorded.

| All four attempted seeds | Fast direct | Fast + async review |
|--|--:|--:|
| Full official raw success (including missing terminal as failure) | **2/4** | **2/4** |
| Identical-RGB successful pairs | 2 | 2 |
| Ordinary inputs | 11 | 11 |
| First authorized input p50 / p95 (4 each) | 2.139 / 2.211s | 0.471 / 2.288s |
| Capture age at guard p50 / p95 (11 each) | 0.28 / 0.99 ms | 0.18 / 0.71 ms |
| Aggregate task active wall | 27.975s | 24.280s |
| Aggregate resource wall incl setup and all model tails | **55.097s** | 156.487s |
| Model requests | 0 | 4 |
| Known prompt / completion tokens | 0 / 0 | 3,193 / 7,245 |
| Aggregate actual model request wall | 0 | 140.222s |
| Model replies late/stale and discarded | n/a | **4/4** |
| Current reviewer responses used (endorsement/veto) | n/a | **0/4** |

The 8B requests used the full native reasoning allowance (one 4,096-token length-limited completion, three natural completions). Every reply arrived after the initial version/episode was superseded, and no reply was applied. The two actual official-clock successes used only the common fast finite-skill candidate and visible-state validation. Both modes completed the same two tasks; the faster B wall timings are measurement/runtime variation, **not evidence of an intellectual contribution by the asynchronous model**. Total actual model cost/time was paid in local computation even after B's UI completed. All 22 ordinary input admissions occurred before the local task deadline; the measured capture ages are the guard's wall age **after receiving** a new browser capture before submitting an input, not physical input delivery latency. No late model reply issued any primitive.

The significant positive is the first actual successes on **new independent MiniWoB++ seeds at the native 10s clock** in this project. Lab 007 and Lab 008 had different seed sets and family mixes, so do not frame them as a paired improvement or general leaderboard result. The important negative is that starting the expensive model on every straightforward task provided no measured quality gain, added four complete requests, and left the strong intelligence too late to help. This is a narrow pixel-bound compositional policy, not general natural language or browser competence. The official-clock outcomes retained failure from vision: in genuine formal runtime conditions dirty-row-band median ~2.39–2.87s and max 5.06s, far above development estimates. OCR/timing stability and semantic proof are meaningful remaining limits.

[Full frozen raw results](../docs/deadline/formal-runs.json) · [Scored rows/pairs](../docs/deadline/scored.json) · [Actual event frames with timestamps](../docs/deadline/frames) · [Evidence card](../docs/deadline/card.png).

![Real native-clock checkbox pair, event images not continuous footage](../docs/deadline/card.png)

The card uses actual RGB after the fourth correct check and before Submit, with recorded capture and evaluator completion times. It is a contact-sheet-style result, not a continuous video or a reconstructed browser.

A supplementary [32 live-browser-transport injected faults](../docs/deadline/live-faults.json), eight each on four previously seen development environments, emitted zero ordinary inputs. Unlike the mock sink, these guards actually queried a live isolated Chrome benchmark; we deliberately injected bad leases/authority/stale capture representations, not actual malicious external web state. This was a separate post-result safety check, not part of formal quality scores or method tuning. All resources were local, no external inference bills or real site/account access.

~~~powershell
# Re-analyze published data without GPU or the benchmark runtime:
python -m deadline_lab.score --input docs/deadline/formal-runs.json --output proof/deadline-rescore.json
python -m deadline_lab.card
# Independent supplementary live-fault check (pinned local browser venv):
& .tools/miniwob-venv/Scripts/python.exe -m deadline_lab.live_faults
~~~

## Next single falsifiable direction: selective full-strength planning in a naturally long task

Do not keep extending a 10-second benchmark timer, make a stronger model think less, or start strong reasoning gratuitously on every explicit button click. One plausible independent next environment is Farama's **BabyAI-MiniBossLevel-v0** in [MiniGrid v3.3.0](https://github.com/Farama-Foundation/Minigrid/releases/tag/v3.3.0), [MIT-licensed](https://github.com/Farama-Foundation/Minigrid/blob/v3.3.0/LICENSE). The [official task](https://minigrid.farama.org/environments/babyai/MiniBossLevel/) mixes object/door navigation, moving objects and composed ordered instructions. It has a natural multi-step horizon and native reward/step budget; independent procedural tasks can require exploration, ordered dependencies and global object relations. It is a noncompetitive local puzzle, not a real account or external device. [Official partial RGB wrapper](https://minigrid.farama.org/api/wrappers/#rgb-partial-img-obs) permits rendered egocentric images. No install or smoke was performed for this proposed next stage.

Keep only the rendered partial RGB, mission text and actual action history; never read grid/object IDs, absolute location/direction metadata, the verifier, expert/bot trajectories or hidden map. A common local visual navigator can track visible landmarks, collision-free observed exploration and simple reversible locomotion. Full planner chooses typed order/relations and subgoals from the same visible-memory evidence, with verifiable safe actions and versioned contracts. A strong symbolic mission parser and finite local navigation are legitimate baselines **if they suffice**, not intentionally weakened algorithms. A fast-only policy, an always-start-strong policy, and a selective policy should share identical local visual and execution capabilities, same per-episode maximum call/token/primitive/official-step budgets, and the same full thinking settings. Selective escalates only on a preregistered visible uncertainty/ambiguity/competing-order condition; an uncertain/unsafe local step must hold. Since the upstream deadline is in steps rather than wall time, report native reward/steps alongside true model wall time and calls/tokens, never pretend model wait is free.

A bounded study could use one small family only: verify the pinned package/license, isolate CPU environment, test four to six separate development seeds with a transparent user-reviewed contract and no symbolic oracle. Gate on ≥4/6 genuine success, no unauthorized state-changing primitive across ≥30 fault checks, and reliable visual/navigation evidence; if this cannot be achieved in ~45 minutes, stop rather than build a task-specific solution. If it passes, freeze four new procedural seeds and three modes; one 4,096-output strong request maximum per episode for each model-using mode, identical step budget, ≤1,800s total measured study wall with enough admission budget for each full triplet. At most eight full local requests; no new GPU training or paid service. If fast-only solves tasks equally well, or the strong planner cannot improve quality, publish that negative. A positive claim requires at least the same primary success/quality as always-strong, strictly fewer actual calls/tokens and no meaningful decrease in independent safe execution relative to the common baseline, with all failures retained. With four triplets this is a feasibility study, not SOTA. If the new family cannot provide an independently useful planning challenge within those limits, stop and maintain the research preview instead of stacking small hand-adapted puzzles.
