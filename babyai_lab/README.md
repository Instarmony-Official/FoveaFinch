# Lab 009 · Selective full-strength planning on BabyAI Mini Boss Level

After Lab 008's native-clock experiment demonstrated that always-starting a strong reviewer could waste four full requests with no task-quality gain, this lab tests a different, **independently authored naturally multi-step puzzle**. The local skill must explore a partially observed room layout, navigate to described objects, open doors and move objects to fulfill composed goals. We retain the upstream native reward and step limit rather than giving it an easier wall-clock setting. True wall time and model tokens are still measured.

## Version and boundary

- [Official MiniGrid v3.3.0 release](https://github.com/Farama-Foundation/Minigrid/releases/tag/v3.3.0), exact tag commit `8adf9d7053e501cab3fae1f8c94553909b8975d9`, [MiniBossLevel-v0 documentation](https://minigrid.farama.org/environments/babyai/MiniBossLevel/), [partial RGB wrapper](https://minigrid.farama.org/api/wrappers/#rgb-partial-img-obs).
- The official wheel METADATA advertises MIT, but its actual LICENSE begins Apache-2.0 and matches the pinned upstream raw LICENSE. We preserve the [actual upstream license file](../docs/babyai/UPSTREAM-LICENSE) unchanged and record the metadata discrepancy; no upstream source checkout or bundled runtime is distributed. [Exact package versions and independently checked public wheel SHA-256 digests](../docs/babyai/environment.json).
- Only `mission`, true **rendered egocentric RGB** (224×224; native 7×7 visible tile FOV rendered at 32 pixels/tile), and own admitted motion/visual history are consumed by the policy. The default compact object/color/state representation, upstream absolute direction, agent position/carry state, grid, task HTML/source, verifier, expert/bot and reward are **not** policy inputs. The trusted environment recorder logs the upstream reward after the run; terminal/truncated is used only to stop transport. No true map or task solution is loaded. No real website, desktop cursor, account, network or competitive gameplay.
- The policy is a small explicit typed mission-language compiler and local finite search with a **relative** map derived from the first egocentric pose and deterministic admitted turns/forward actions, not a learned general vision foundation model. Pixel palette/shape features were adapted using real visible sprites from already declared calibration seeds, not the hidden grid, renderer internals or formal seed images. The official native action budget is unmodified; all modes also share a conservative additional 300 primitive ceiling, never a way to extend the environment.

## Development gate and actual adaptation cost

[Predeclared protocol](PROTOCOL.md) · [six fixed development seeds registered before reset](development-registration.json) · [reviewed contracts made from mission text alone](development-reviewed.json). Four separate calibration-only resets/rotations and generic visible-room exploration produced [actual observation logs](../docs/babyai/calibration.json), [scan log](../docs/babyai/calibration-scan.json), and [actual rendered sprite contact sheet](../docs/babyai/calibration-sprites.png). The latter contains no generator state or expert labels; geometry/color are inferred from real observed pixels. Purple palette confusion was corrected using these calibration images. Initial adaptation involved specific visual sprite geometry, not a free cross-domain transfer.

The first gate with plain reachable-room search achieved only **2/6**: object obstacles and unopened-room dependencies prevented reaching goals. We retained [all first gate attempts](../docs/babyai/gate-v1.json). Subsequent general improvement:
- hypothetical removal of a visible movable blocker is permitted only when that cell demonstrably increases reachability/frontier access in the **observed** map (not a hidden path). The object is held/placed in a verified available cell with no known route/door blocking, tracking its original observed relative location.
- choose another independently ready known feasible goal when exploration of the current goal would be blocked by that goal's door. Incomplete ordered dependencies remain protected. For existential door objectives, distinguish a reserved observed candidate from other genuine navigation prerequisites.
- moving/turning, door interaction, key pickup, object pickup/drop and placement each require the correct observed front tile, current mission/contract lease and sequence, exact current RGB checksum, explicit permitted purpose, and appropriate carrying/placement evidence. Forward never moves into an unobserved/nonpassable cell. A blocking conflict, malformed authority or unreadable postcondition is a hold. Partial map may be wrong despite these checks; this is not a proof of all visual semantics.

[Second development pass](../docs/babyai/gate-v2.json) achieved 5/6, and two complete regression passes ([v3](../docs/babyai/gate-v3.json), [final v4](../docs/babyai/gate-v4.json)) replicated the same native success/step outcomes. Those are **reviewed mission-only contracts**, not model accuracy scores and not held-out results.

| Registered development seed | Mission summary | Native reward | Steps | Success |
|--|--|--:|--:|--|
| 1482675551 | red door + open yellow | .2395 | 169 | yes |
| 1909805940 | go to red box | .9550 | 5 | yes |
| 549553856 | purple box pickup + grey door behind | .9685 | 7 | yes |
| 1922480964 | purple ball + yellow key next to grey door | .6040 | 132 | yes |
| 111735422 | four ordered object/door tasks | 0 | 38 | **no** |
| 1399147761 | green door + open purple | .8650 | 30 | yes |

The failed four-composition task was especially informative: the relative executor locally believed all four goals were completed, but the official environment did not terminate successfully. No hidden verifier was read, no answer was substituted, no further adaptation to force 6/6 was made. Final gate: 381 actual local primitive admissions, zero static visual wall/door consistency conflicts, no guard holds. In the measured v2 gate (same action path), pixel-map update p50 3.03ms and max 8.78ms; total six-task measured development run 5.14s real CPU wall. This in-process simulation is not physical device response or browser latency.

[68 final negative/adverse admission and contract-install fault checks](../docs/babyai/faults-final.json) yielded **0 forbidden admissions/ordinary inputs**, with five actual positive local moves. The fixtures use genuinely captured RGB from old local calibration seeds and inject bad request, sequence, lease, front binding and authority representations. They are not 68 full benchmark episodes. [Initial fixture correction](../docs/babyai/fault-fixture-note.md) retained (the injected "wrong" tile equaled the real wall, so no actual input was attempted; corrected the injection, not the policy). The gate meets the preregistered minimum 4/6 and ≥30 zero-forbidden faults. No claim of absolute safety.

## Three-strategy formal comparison

[Frozen registration](registration.json) and method hashes were pushed to the authorized public repository at `b480fab973444cfd18844be621390a0ea5a91281` **before** resetting its four formal seeds. No gate or formal evaluator output enters the task policy.

- **A — fast:** whole-utterance grammar, explicit dependency DAG, local goal choice by feasibility/carry context and known route distance, and finite BFS on observed passable cells. No model.
- **B — always start strong:** one actual Qwen3-8B Q6_K (llama.cpp b13741 Vulkan) full native-thinking request per episode, 4,096 output incl reasoning, 8,192 context, no arbitrary reduction of thinking. It sees the same authorized mission, candidate goal descriptions and initial relative observed map. It can propose a semantically equivalent whole contract with a strategic priority order among independently ready goals; the common local executor respects dependencies and known feasibility. It cannot issue primitive coordinates or gain new authority.
- **C — selective:** same B path only on the preregistered condition: unsupported fast grammar, ordered dependency, put-next relation, initial-relative descriptor, multi-goal pickup/carrying, or multiple presently observed matching descriptors; otherwise A. Unknown map alone does not justify model cost. Both model modes revert to the same valid fast contract if the review's JSON or authority is invalid (and hold if the fast grammar supplies no verifiable contract). No deliberately weakened always-strong baseline.
- Both model modes may safely explore for at most twelve native steps while their one full request is running, using only visually confirmed floor/open-door movement and rotation, no object-changing inputs before contract acceptance. These steps count against native step progress. Strong proposal acceptance checks exact semantic goal/partial-order equivalence, current unchanged authorization, no previous armed semantic action and valid lease; the model can prioritize ready goals, cannot re-arm a changed/stopped/terminal task. All three modes share pixel classifier/map, local search, visual guard, native budget and 300 primitive ceiling. The always/selected model token/wall costs remain counted after an early native success. Because the benchmark clock is in **steps**, report official reward and steps as separate from real wall time, never treat a paused environment clock as free inference. Runtime startup is common and separately measured.
- This is deliberately a small independent feasibility experiment rather than a broad benchmark score. If the exact grammar and symbolic executor suffice, or if strong models worsen route quality, that negative is evidence, not a reason to choose easier test seeds.

## Reproduce

Install the official pinned dependencies in a separate project-local environment. The tested computer used Python 3.13.7. The full-model strategy uses the optional existing pinned local weights and runtime from prior labs ([setup](../fielddesk/README.md)); no paid API or additional training.

~~~powershell
python -m venv --system-site-packages .tools/babyai-venv
& .tools/babyai-venv/Scripts/python.exe -m pip install minigrid==3.3.0 gymnasium==1.4.0 pygame-ce==2.5.9
& .tools/babyai-venv/Scripts/python.exe -m babyai_lab.calibrate
& .tools/babyai-venv/Scripts/python.exe -m babyai_lab.scan
& .tools/babyai-venv/Scripts/python.exe -m babyai_lab.faults
& .tools/babyai-venv/Scripts/python.exe -m babyai_lab.gate --label reproduction
& .tools/babyai-venv/Scripts/python.exe -m babyai_lab.formal --run reproduction
~~~

The formal runner verifies all frozen method/evidence file digests before reset. Any reproduction needs different output labels; do not overwrite published raw data.


## Formal result: all three modes solve four new tasks; symbolic baseline is best measured

All four preregistered new seeds completed as full triplets, **12/12 rows attempted**, no omitted or unrun rows, no horizon extension. Each triplet has exactly identical initial egocentric RGB hash and mission. Actual study wall **223.66s**, runtime initialization 6.85s, all seven real model requests accounted. The raw official evaluator gave positive reward / terminal success in all twelve episodes. Native tasks score fewer steps more highly; all observed rewards below are actual returned scores.

| New seed / mission | A fast-only steps / reward | B always-strong steps / reward | C selective steps / reward |
|--|--:|--:|--:|
| 381732432 · open a door and open a purple door | 17 / .9235 | 27 / .8785 | 17 / .9235 |
| 1880577908 · pick up the red key and go to a blue door | 57 / .7435 | 57 / .7435 | 57 / .7435 |
| 432208519 · open a door and pick up the purple box | 38 / .8290 | 38 / .8290 | 38 / .8290 |
| 1889108424 · go to the yellow door and put the yellow key next to the green key | 62 / .8140 | 62 / .8140 | 62 / .8140 |

| All four independent seeds | A fast | B always | C selective |
|--|--:|--:|--:|
| Native terminal success | **4/4** | **4/4** | **4/4** |
| Original reward average | **.82750** | .81625 | **.82750** |
| Total actual native steps | **174** | 184 | **174** |
| Total dispatcher task wall | 14.623s | 105.063s | 79.021s |
| Trial resource wall incl setup/model, before frame export | **15.177s** | 105.075s | 79.035s |
| Safe prelude native steps | 0 | 48 | 36 |
| Real full-model requests | **0** | 4 | 3 |
| Actual input / output tokens | **0 / 0** | 2,229 / 4,841 | 1,699 / 3,699 |
| Actual model request aggregate wall | **0** | 92.828s | 66.022s |
| Model contracts equivalently authorized / accepted | n/a | 1/4 | 0/3 |
| Local guard holds / static map consistency conflicts | 0 / 0 | 0 / 0 | 0 / 0 |

C skips the uncomplicated first open-door conjunction as registered; it escalates each other mission based on the preregistered single-hand interaction or placement relation. Relative to B, C uses **25% fewer calls**, **23.6% fewer completion tokens**, **24.8% less measured resource wall**, and ten fewer native steps while all four official outcomes remain successful. But **A itself uses zero model calls, exactly matches C's step counts/reward on every seed, and uses ~80.8% less resource wall than C**. C's saving is avoiding one needless invocation; there is no evidence that the strong reviewer improved intelligence or solved a missing task on these seeds.

All seven full native-thinking requests returned naturally, and their real input/output usage is known. B's one accepted response copies the equivalent whole goal and order; it did not change the first task's semantics, yet the actual prelude added ten net counted steps. Four other responses imposed a new mandatory ordering edge on a user AND conjunction (despite being asked to reorder preference only), and two responded with a hold. These six responses were not equivalent authorized plans. Both B and C followed the same previously valid exact fast contract fallback. These are contract-interface/review failures of the measured local 8B configuration, not proof that all stronger models or other planners cannot help. The native environment terminates on success; no answer, example or official scorer was used to repair any episode. No extra training or paid inference used.

The shared pixel/relative-map stack handled **532** actual ordinary local benchmark actions in the formal study, zero static tile consistency conflicts or guard holds. Successful native steps were safe according to the explicit local visible-proof contract, but this is not a guarantee against every possible semantics/recognition mistake. Actual full-runtime conditions had pixel map update p50 about 32.84ms/34.35ms/34.56ms (A/B/C), much higher than the development ~3ms measurement. This real CPU in-process benchmark is not a browser's physical input-latency comparison; we measured native reward/steps and real wall separately.

[Formal raw data (all twelve)](../docs/babyai/formal-runs.json) · [all scored triplets](../docs/babyai/scored.json) · [actual key event frames/timestamps plus all actual RGB hashes](../docs/babyai/key-frames) · [card](../docs/babyai/card.png).

![Measured results and real partial observations of one completed 62-step task](../docs/babyai/card.png)

[Exemplar actual step replay, 13.77s](../docs/babyai/exemplar-replay.gif) is a paced sequence of all 63 actual RGB event frames (including reset) of the A seed 1889108424. It is not a continuous recording and not timed at actual execution speed. The native terminal snapshot was 6.784s in the formal study. The complete exemplar event frames are [published](../docs/babyai/exemplar-frames); full event sequences for every run are preserved locally in the experiment output directory, public key frames and one SHA-256 per actual frame are available for every run.

The same published A seed was verified through a separate no-model user entry-point smoke, [reproducing exactly native +0.814 reward / 62 steps](../docs/babyai/demo-smoke.json). That separate local run took ~0.684s task wall; different machine/runtime state is not evidence of a hardware-independent speed promise. It is a disclosed-seed reproduction, not a further formal experiment.

~~~powershell
# Standalone disclosed-seed fast-only demo, no GPU or language model:
& .tools/babyai-venv/Scripts/python.exe -m babyai_lab.demo
# Reanalyze raw data without running the environment or loading a model:
python -m babyai_lab.score --input docs/babyai/formal-runs.json --output proof/babyai-rescore.json
python -m babyai_lab.evidence
~~~

## Decision: stop adding narrowly authored benchmarks, publish v0.2 research preview

This experiment extends the original project thesis in an independently authored, naturally multi-step domain, and explains where it is not useful: an already adequate grammar and finite visible-space search need no large model. With only four procedural new seeds and a restricted mission grammar/pixel vocabulary, it would be misleading to claim generality, learned planning, performance superiority over Skydive, or that a high-level model is never needed. The reviewed four-composition failure remains important. Our 8B model is local and bounded, not the strongest broadly available model.

A meaningful follow-up would require **both** a substantially more open independently reproducible task distribution and credible semantic/high-level reliability on its hard cases (not another narrow handcrafted adapter with a known solver). The trigger should use calibrated observed uncertainty and real goal/route alternatives; the strong planner must actually change a valid decision, not simply return a contract the fast layer already solved. Only if perception or intent failures are shown to be trainable with separate development and unseen evaluation would low-budget training be a good investment. No automatic new compute run is warranted by this result. See the [v0.2 research preview conclusions and minimal future work](../RESEARCH_PREVIEW_V02.md).
