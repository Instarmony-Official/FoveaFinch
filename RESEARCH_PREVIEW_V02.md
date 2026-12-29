# FoveaFinch v0.2.0-preview · research evidence and independent reproduction

**A fast, verifiable local execution layer is useful. An expensive reasoning model should not be summoned just because it can be.**

This research preview extends the immutable [v0.1.0-preview](https://github.com/Instarmony-Official/FoveaFinch/tree/v0.1.0-preview) (Labs 001–007) through Labs 008–009. It is an evidence release, not a production CUA, general-intelligence benchmark win, or head-to-head against Skydive. Everything runs inside authorized, isolated local environments. No paid model API or paid cloud training was used.

## What the experiments actually establish

| Evidence | Result | Scope and counterexample |
|--|--|--|
| [006 · Garden Dispatch](dispatch_lab/README.md) | Both real same-8B modes 4/6 strict success. On four quality-matched successes, sparse finite search 41.763s / 1,886 completion tokens vs direct per-step 346.381s / 16,014. | Matched controlled finite-skill quality, 87.9% lower actual wall / 88.2% fewer completion tokens. Two initial shared model failures remain included in the all-attempt analysis. |
| [007 · Independent MiniWoB++](miniwob_lab/README.md) | Both synchronous-first modes 0/4 at official 10s. One separate relaxed 300s pair sparse raw +1 vs direct -1. | Only 10 of 48 preregistered rows attempted at bounded stop. No matched external success; no equal-quality speed/cost claim. Original clock failed. |
| [008 · Deadline-aware MiniWoB++](deadline_lab/README.md) | On four new pairs at the original 10s clock, fast-only and fast+async full-thinking reviewer each 2/4. Both correctly completed button and checkbox seeds. | All four model replies stale, 0 applied, 7,245 output tokens and 140.22s actual model request wall for no quality gain. Two tasks failed in each mode; one missing terminal reward retained as failure. |
| [009 · Independent BabyAI MiniBossLevel](babyai_lab/README.md) | Four new triplets, all three strategies 4/4 native successes. Fast-only 174 steps / reward .8275 / 15.18s resource wall / 0 model calls. Always-strong 184 steps / .81625 / 105.07s / 4 calls. Selective strong 174 steps / .8275 / 79.03s / 3 calls. | Selective saved 25% calls, 23.6% completion tokens and 24.8% actual resource wall relative to always-strong, while matching or improving native quality on these four seeds. **It added no quality over fast-only, which used zero model calls.** 6/7 model replies contained non-equivalent ordering or a hold; exact fast fallback preserved quality. |

The positive pattern in Lab 006 and the independently authored native-time counterexamples in Labs 007–008 matter together. Lab 009 additionally shows that a transparent explicit grammar and local pixel/relative-map search can solve meaningful multi-step independent puzzle tasks without a language model. Starting full reasoning does not itself create higher intelligence. Always-strong and selective both had the same visual executor and one full native-thinking request maximum; the selected mode simply avoided one unnecessary request and its action prelude. Nothing here establishes a comparison with a proprietary service or broad benchmark score.

[![Actual BabyAI formal outcomes and visible final object placement](docs/babyai/card.png)](docs/babyai/exemplar-replay.gif)

[13.77s actual-step frame replay](docs/babyai/exemplar-replay.gif): the fast-only official task takes 62 native steps, ends with reward +0.814 (actual captured terminal 6.784s in the formal study). These are actual egocentric rendered snapshots paced for viewing, **not a continuous realtime video**. The published demo entry also reproduced the same reward and 62 steps in a separate no-model run; elapsed time differs when the runtime/machine conditions change.

## Quick start (work locally, no accounts)

Clone this repo/tag or open the same local project. These local browser HTML entry points need no model:
- [Original Paper Birds](index.html): open in a modern browser and play the explicitly labeled grammar demonstration; change the goal, then stop or export a successful image.
- [Field Desk](fielddesk/index.html): review/edit and confirm a typed mission, then watch actual pixel-only local adaptation to withdrawals and constraint changes.
- [Garden Dispatch](dispatch_lab/index.html): review the resource mission and arm the local finite search. Manual/example mode is not a measured language-model result.

For optional real local 8B proposals, follow the pinned verified GGUF/llama.cpp [setup](fielddesk/README.md); local GPU runtime and separate optional 6.73 GB upstream weights are required. Then run `python -m dispatch_lab.serve --backend llama` and open http://127.0.0.1:8793/. Use the reviewed typed contract boundary and Escape/Stop. No desktop-wide input hook is present.

To reproduce the newest **no-model independent puzzle** entry point (Windows local project environment):

~~~powershell
python -m venv --system-site-packages .tools/babyai-venv
& .tools/babyai-venv/Scripts/python.exe -m pip install minigrid==3.3.0 gymnasium==1.4.0 pygame-ce==2.5.9
& .tools/babyai-venv/Scripts/python.exe -m babyai_lab.demo
~~~

This runs the published independent seed 1889108424 with the original native environment and local pixel/relative search, prints official reward/steps, and saves actual event PNGs and result under `proof/babyai-local-demo/`. Use `--output proof/another-demo` for another invocation. It is a headless in-process environment, not an OS mouse/browser agent. The published seed is disclosed; replay is not a new held-out evaluation. The official pinned upstream LICENSE file is Apache-2.0, although wheel metadata says MIT; the exact file and verified package hashes are retained in [environment manifest](docs/babyai/environment.json).

## Independently analyze the archived evidence (no GPU)

The raw logs, seeds, method hashes, environment manifests and post-run scorers are public. Re-analysis does not send actions or need any model:

~~~powershell
New-Item -ItemType Directory -Force proof | Out-Null
python -m miniwob_lab.score --input docs/miniwob/formal-runs.json --output proof/lab007-rescore.json
python -m deadline_lab.score --input docs/deadline/formal-runs.json --output proof/lab008-rescore.json
python -m babyai_lab.score --input docs/babyai/formal-runs.json --output proof/lab009-rescore.json
python -m pip install pillow
python -m babyai_lab.evidence
~~~

Each of the three scorers regenerates the corresponding published scored JSON from raw. The archived native visual replay uses actual RGB hashes and preserved frames. See the individual lab READMEs for exact runtime/model commands, native environment pinning, prerequisites, control boundaries, all failed/unfinished trials, and stop rules. Use new local output labels; never overwrite the original reports.

## Full experiment index

Labs 001–007: [v0.1 experiment and reproduction index](RESEARCH_PREVIEW.md).
- [008 source/method and results](deadline_lab/README.md) · [raw](docs/deadline/formal-runs.json) · [actual screen evidence](docs/deadline/card.png)
- [009 source/method and results](babyai_lab/README.md) · [all twelve actual raw episodes](docs/babyai/formal-runs.json) · [scored triplets](docs/babyai/scored.json) · [actual event-frame replay](docs/babyai/exemplar-replay.gif)

## Where we stop, and the smallest worthwhile future work

The transparent, domain-bounded symbolic baseline outperformed or matched optional model-heavy routes on the new independent puzzle. It also relies on an explicit small mission grammar and a perception adapter; we have **not** demonstrated that higher-capability reasoning is generally unnecessary. The independent browser deadline experiments exposed unreliable vision and the first-decision latency bottleneck; the blind compiler tests in Lab 004 also remain well below a reliable unsupervised contract target. The local 8B full native reasoning is not a synonym for the strongest available model.

This preview is a useful reproducible research stopping point. Do not run another hand-adapted task family just to keep adding positive cards. The next investment is justified only by an externally meaningful gap:
1. **More open and independent goals/visual states.** Choose a legally usable isolated task distribution where a compact typed grammar and finite search have an independently measured limitation. Freeze new tasks before tuning; preserve a strong symbolic baseline and actual failures. No real account automation or task-specific answer tables.
2. **Strong planner reliability and deadline-aware interfaces.** Measure whole-goal semantics and uncertainty, acceptance precision/coverage, first safe input, asynchronous proposals that actually change a verifiable decision, model load/wall/token usage and stale replies. Improve OCR/vision tail stability and revalidation without weakening proof. Compare selective escalation with both fast-only and always-strong using equal visible evidence and native task rules.
3. **Training only if the bottleneck is established.** Consider small, task-independent perception or intent/uncertainty training only after repeated independent failure evidence identifies a trainable problem. Separate development from a newly authored held-out test, compare with zero-training baselines and report computation/quality honestly. Do not treat free cloud credit as a reason to train, use protected data, mix accounts to bypass limits or spend outside authorized budgets.

[Safety](SECURITY.md), [third-party notices](THIRD_PARTY.md), [Apache-2.0 source license](LICENSE). Original project: Instarmony-Official and FoveaFinch contributors.
