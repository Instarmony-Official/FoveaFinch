# FoveaFinch · 帧雀

[v0.1 research preview and experiment index](RESEARCH_PREVIEW.md) · [Apache-2.0](LICENSE) · [Safety](SECURITY.md)

**Pick the moment, not just the next frame.** A local-first experiment in combining a revisable high-level decision with a fast, bounded, screen-only action loop. A roughly 13-second paper-bird photography scene is the first test, not a claim of general-purpose desktop intelligence.

**Research preview results:** in the controlled Garden Dispatch skill, the same full-thinking 8B modes achieved 4/6 strict success each. Four matched successes consumed 41.76s vs 346.38s and 1,886 vs 16,014 output tokens. On independently authored MiniWoB++, both modes scored 0/4 at the original 10s deadline. One separately relaxed pair showed transferable execution but no equal-quality comparison. [Start with the evidence and its boundaries](RESEARCH_PREVIEW.md).

**只拍这一瞬。** 先告诉摄影师拍谁；红鸟穿过光带才按快门。半途改主意，旧动作票立即作废，新指令接管。相机只在这个页面里按，不会动你的系统鼠标。

[![The real two-stage local GPU run, with four successful exposures and two decisions](docs/field-desk.png)](docs/demo-short.mp4)

**Watch:** [15-second, normal-speed highlights; waits explicitly cut](docs/demo-short.mp4) · [49.8-second, uncut run](docs/demo-full.mp4) · [timed action log](docs/recorded-run.json).

**实录里发生了什么？** Qwen3-4B-Instruct-2507 在本机 RTX 5070 Ti Laptop 上两次接受指令，先拍红鸟，再改拍蓝鸟。4 次曝光全部命中（红 2、蓝 2）。这次测得两条高层指令往返 **15.3 秒 / 21.2 秒**；下方的 **66.7 毫秒**是已拿到动作票后、光带机会出现到快门按下的中位数，**不是模型思考速度**。这也是下一步最值得优化的地方。

### Decision latency: three clocks, not one

| Run | Browser round trip (decision 1 / 2) | Model generation (1 / 2) | Outcome |
|---|---:|---:|---|
| [Uncut recording](docs/recorded-run.json), other measurements also active | 15.25 / 21.21 s | 11.96 / 12.61 s | 4 correct exposures |
| [Separate restarted server and clean browser](docs/restarted-run.json) | **105.66 / 4.63 s** | 7.94 / 4.60 s | 4 correct exposures, PNG export and UI controls verified |

The second run's first request included initialization. We did not record its exact load subinterval and do **not** label the entire difference as weight loading. In a *different* cold semantic-probe run, backend time was 43.83 s, including 29.45 s to initialize the model (tokenizer, weights and device transfer) and 3.90 s to generate the selector. Remaining time includes imports and other overhead. This laptop measurement is not a hardware-independent speed promise. The live UI reports real elapsed planner wait separately from scene time; expiry/timeouts and unsuccessful stages do not masquerade as completed demonstrations.

## Try it

- **No install:** open `index.html` in a modern browser. Press **播放双阶段演示**. This is the explicitly labeled **grammar** backend, **not model inference**. Type a new instruction or export the most recent successful exposure as a PNG card. Click the viewfinder to take a manual shot. `python bundle.py` builds a single-file offline preview.
- **Real local model (Windows):** install a suitable Python/PyTorch build for your CPU/GPU and `python -m pip install -r requirements-model.txt` in a project environment. Run **one** of the pinned official model downloads below; then double-click `start-local.cmd` or run `python serve.py` and open **http://127.0.0.1:8786**. The server never downloads a model during inference.
- **Controls:** 演示 = two-stage scripted user instructions; 应用指令 = revoke old ticket and take the current request literally; 改拍蓝鸟 / 就近取景 / 暂停拍摄 = editable examples; Esc / ■ = stop. Changing focus, hiding the tab or going offline disarms the run.
- **No published backend, accounts, hosted inference, API key or paid compute required.** First model load is a cold start. A local inference run is not energy-free, and GPU cost is not comparable to an unmeasured remote service.

~~~powershell
# From the project folder. 0.6B: ~1.52 GB; optional stronger 4B: ~8.06 GB.
python fetch_model.py
# or: python fetch_model.py --4b
python serve.py
~~~

Model files stay under ignored `.models/`. On a fresh system internet is required **only** for installing dependencies / downloading weights. The planner prefers a complete 4B checkpoint, otherwise 0.6B. To explicitly select a compatible local Qwen chat model, set `FOVEA_MODEL` to its **local directory** before starting the server. No remote model code is executed. The local checkpoint must support a Transformers chat template and generate the small JSON selector. Invalid or conflicting proposals produce no action.

## What actually makes decisions?

| Layer | Implementation | Input / output |
|---|---|---|
| L3 · select | Genuine local Transformers text generation with a strictly validated JSON selector, or labeled grammar fallback | Latest instruction → policy (direct / nearest / farthest / stop, color requested/excluded). Exact spatial ranking is grounded deterministically against **pixel-derived** bird sightings. The grammar has a narrower language than the model. |
| L2 · schedule | Versioned, expiring action ticket; adaptive observation cadence | Samples more slowly far from the visible anchor and quickly when close. New intent revokes the old ticket *before* waiting for inference; a late answer cannot reinstate it. |
| L1 · see | Browser RGBA color segmentation, not an object detector trained on the task | Current pixels → colored centroids and a visible light-band anchor. No DOM actor lookup or world coordinates. One bird per color is an explicit limitation. |
| L0 · act | Sandboxed pointer event | Re-check anchor, ticket version, cooldown, expiry and budget. The event is generated **in-page** on the canvas, not via OS input. |

The synthetic environment (`world.js`) owns its RNG, actor positions and scorer. `agent.js` takes a frame buffer and cannot import the scorer. Shared-process separation is by implementation and test, **not** a security sandbox for untrusted extensions. The experiment harness can inspect true opportunities **only to grade after decisions**; it does not reveal them to the controller. The model is a constrained **language** selector, not a VLM recognizing arbitrary objects. The only actual imagery used for action is the rendered scene.

## First result: adaptive capture

**Same game, same two fixed goal tickets, same 16 seeds and 70 target opportunities.** The following is a cadence ablation in this lab, **not** an evaluation against Skydive or any proprietary service. Reaction time means simulated time from entering the scoring band to a **successful** click; misses are reported separately.

| Observation policy | Captured / possible | Wrong shots | Pixel reads | Hit reaction p50 / p95 |
|---|---:|---:|---:|---:|
| Adaptive 16.7–200 ms | 69 / 70 | 0 | 3,320 | 66.7 / 100 ms |
| Fixed 60 Hz | 69 / 70 | 0 | 12,784 | 66.7 / 100 ms |
| Fixed 100 ms | 69 / 70 | 0 | 2,144 | 116.7 / 166.7 ms |
| Fixed 250 ms | 40 / 70 | 0 | 864 | 133.3 / 233.3 ms |
| Fixed 500 ms | 19 / 70 | 0 | 432 | 150 / 216.7 ms |

Adaptive read **74% fewer full frames** than 60 Hz at equal capture count and p50/p95 in this scenario. The 100-ms baseline reads fewer frames still and matched capture count but reacted later. This does **not** establish 74% less energy, wall time, money, model usage or accuracy on a new task. The ablation holds two target selections fixed, so it cannot measure the value of high-level intelligence.

## How well did the planner understand?

On the **16 disclosed development probes**, the final local 4B JSON planner produced the expected target or stop action 16/16. The cases include Chinese/English revisions, cancellation, nearest/farthest swaps, and explicit exclusions. These small synthetic tasks guided development; they are not independent general-language validation. [All prompts, scenes, model identity, token counts and observed answers](docs/semantic-probes.json).

**Scene-swap check:** four additional utterances × three visual layouts. The words stay fixed while the nearest/farthest eligible bird changes. The local 4B planner selected the expected target in **12/12** and preserved both the intended relation and excluded color in **12/12**. The test scores both to avoid rewarding a lucky color guess. [Independent scene-swap cases and per-case results](docs/scene-swap-probes.json). These are still hand-authored toy scenes with a shared vocabulary, not a broad capability benchmark.

The restarted 4B browser test separately checked two goals, four exposures, PNG download, a typed stop instruction and Esc. Browser safety tests also passed for the direct-file entry, narrow mobile viewport, blur/offline stops, live elapsed wait, and rejection of a deliberately late response after cancellation. The stub in that negative test is **only** for revocation, never used to score language capability.

An initial letter-decoding 0.6B prototype passed only 5/16. A stronger 4B with a poorly factored single-token interface still passed just 7/16. Often it treated a desired color as the banned color. Generating the **whole JSON selector**, then rejecting invalid schemas, fixed these observed cases. Better hardware/model size alone did not fix the interface. A GPU query, screenshots and plausible-looking prose are not evidence that a target was actually selected.

## Reproduce

~~~powershell
node check_core.js
python -m pip install -r requirements-test.txt
# Start serve.py in another terminal; tests use an isolated browser, not a personal profile.
python safety_e2e.py
python semantic_eval.py
python counterfactual.py
python e2e.py
python benchmark.py
# Optional: FFmpeg + Playwright's video encoder are required for a silent live recording.
python capture.py
~~~

Tested in Chrome on Windows. Set `FOVEA_BROWSER=msedge` to use installed Edge. `FOVEA_URL` can select another **loopback** test port. The interactive round uses browser wall time (first inference is pre-roll); the reproducible benchmark is stepped at a fixed simulated 60 Hz. Full local diagnostics and video are written to `proof/`, which is not uploaded by default.

## Lab 002 · Glass Gallery

[New monochrome, multi-step comparison](gallery/README.md): 8/8 vs 5/8 tasks correct, 8 vs 24 model calls, 69.2% fewer input tokens, plus a pixel observer optimization with identical outputs. Not every matched task completed faster. [Evidence card](docs/gallery/card.svg) · [8.9-second paired event replay](docs/gallery/comparison-replay.mp4). Same-weight direct CUDA initialization was about 52–54% shorter in two order-reversed tests, but warm decoding was slower; it is opt-in only. [Latency notes](docs/gallery/latency.md). Adds shape/texture vision, ordered natural-language goals and matched one-step vs sequence-ticket execution. The former paper-bird demo remains unchanged as the interactive entry point.

## Lab 003 · Dynamic Gallery

[Dynamic contracts, versioned revocation and scoped re-planning](dynamic/README.md). The scene can withdraw a specimen and change visible prohibition rules during execution. Across 32 attempts, fixed 0/8 vs whole/scoped/symbolic 6/8 exact successful tasks, zero illegal exposures. Scoped repair used 52.7% fewer repair input tokens than whole, with similar model time; exact symbolic needed no repair calls. The two incorrect initial contracts and first compiler failure diagnostic are retained. [Evidence card](docs/dynamic/card.svg) · [19.94-second four-way event replay](docs/dynamic/comparison-replay.mp4).

## Lab 004 · Intent compiler — explicit negative result

[40 independently authored, frozen blind instructions](compiler_lab/README.md): direct 16/40, independent review 18/40, decomposed 20/40. Exact executable contracts 10/28, 10/28, 13/28; no method reached the preregistered reliability threshold. [Evidence card](docs/compiler/card.svg) · [all 120 raw predictions and labels](docs/compiler/holdout-scored.json). The low-latency executor remains independent; unvalidated local language-model output must not autonomously arm a user task.

## Lab 005 · Field Desk — real interactive dynamic browser

[Open the reviewed-contract gallery locally](fielddesk/README.md). Across 24 actual Chrome missions using the same 12 confirmed typed contracts, adaptive and practical fixed-60-Hz policies each succeeded 12/12, all 72 exposures legal. Adaptive used **49.7% fewer full frame reads**, but observed sudden changes later at p95 (66.8 vs 12.6 ms); there is a genuine cost/response tradeoff. All 36 adverse UI/transport injections passed. [Evidence card](docs/fielddesk/card.svg) · [all raw browser trial data](docs/fielddesk/browser-comparison.json). Open `fielddesk/index.html` with no model, or `python -m fielddesk.serve --backend transformers` (local 4B) / `--backend llama` (optional verified 8B), then visit http://127.0.0.1:8791/. Review/edit and explicitly confirm the typed proposal; all rapid input stays inside the page.

The official 8B Q6_K thinking follow-up also completed: only 3/10 exact on the prespecified serial subset, six length-limited completions under the 1,024-token budget. The larger local configuration has **not** demonstrated reliable automatic authorization; it is not a ranking of model capability under adequate reasoning budgets. [Complete paired model outcomes](docs/fielddesk/larger-subset-scored.json).

[15.24-second captioned real browser highlights](docs/fielddesk/fielddesk-highlights.mp4) · [59.92-second uncut recording](docs/fielddesk/fielddesk-full.mp4). The 8B proposal exhausted its output budget; the reviewer corrected and confirmed before three successful exposures. This is a fail-closed integration result, not autonomous 8B understanding.

## Lab 006 · Garden Dispatch — full reasoning, sparse execution

[New resource-aware task domain](dispatch_lab/README.md): independently authored 12 new bilingual instructions, 8B Q6_K thinking with up to 4,096 native output tokens achieved 8/12 exact vs 5/12 for 4B direct (different runtimes and reasoning budgets). On the six preselected real-browser missions, both same-8B modes achieved strict success 4/6 (two shared initial length-limit failures counted). All four successful pairs had **the same specified primary objective** and every action was legal and currently optimal. With the common initial compile counted for both, sparse finite-skill execution used 41.76s vs 346.38s, 1,886 vs 16,014 output tokens, and 4 vs 12 model calls across the four matched successes. This is equal measured quality and **87.9% lower total wall time / 88.2% fewer output tokens** in a known skill, not a real-world or general-agent comparison. All-six totals including both failures are published.

[13.44-second actual captioned comparison](docs/dispatch/D01-highlights.mp4) · [4.52-second uncut sparse recording](docs/dispatch/D01-sparse-full.mp4) · [174.96-second uncut direct recording](docs/dispatch/D01-direct-full.mp4) · [evidence card](docs/dispatch/card.svg) · [all paired measurements](docs/dispatch/browser-scored.json). No paid inference, no speed-up of the raw recordings, initial model compile cost counted separately. Open `dispatch_lab/index.html` locally to try the manual board, or run `python -m dispatch_lab.serve --backend llama` for a genuine optional local 8B proposal.
## Lab 007 · Independent external browser benchmark transfer

[Official MiniWoB++ v1.1, pinned MIT upstream](miniwob_lab/README.md): task text + RGB, local OCR/vision, ordinary coordinate/key/text input only. Both same-8B modes timed out on all four official checkbox-transfer test-mode seeds (**0/4 vs 0/4, original 10s clock unchanged**). In a separate, explicitly nonstandard 300s condition, the one attempted pair had sparse raw +1 (six actual inputs, 95.42s from reset) vs direct raw -1 (one input, 356.10s actual wall including the late model reply). 2,341 vs 14,966 output tokens; **no matched successful pair, no equal-quality external savings claim**. 10 of 48 planned rows attempted; 38 unrun because the fixed preregistered study budget could not admit the next full pair. Development OCR misses and real integration cost retained. The external deadline and perception overhead are genuine bottlenecks. [Evidence card](docs/miniwob/card.svg) · [Actual event screenshots, not continuous video](docs/miniwob/contact.png) · [Raw formal data and all unrun rows](docs/miniwob/formal-runs.json) · [Scored pairs](docs/miniwob/scored.json).

## Lab 008 · Original-deadline fast candidates plus asynchronous full thinking

[Deadline-aware transfer](deadline_lab/README.md): predeclared development gate improved across four retained iterations to 7/8 original-clock successes; 59 injected mock-sink and 32 supplementary real browser transport faults emitted zero forbidden ordinary inputs. On four new independently generated MiniWoB++ paired seeds, both the fast-only strategy and the identical fast strategy with concurrent full-thinking 8B review achieved **2/4** strict success. Both truly solved the button and checkbox tasks within the original 10s deadline. All four model replies arrived stale, no reply was applied, and the asynchronous condition consumed 7,245 additional output tokens and 140.22s model request wall. This is a native-clock fast-layer success and an explicit negative result for always-start-strong review, not a reason to attribute browser timing variation to model intelligence. The other two task families failed; one nonterminal result is retained as missing reward/failure. [Raw runs](docs/deadline/formal-runs.json) · [Paired analysis](docs/deadline/scored.json) · [Actual screen evidence card](docs/deadline/card.png).

## Boundaries & next experiment

This is an early reproducible research preview of a working *coordination pattern*, not top-tier intelligence, universal screen control, or a Skydive head-to-head. The internal finite-skill comparison has measured same-quality savings; the independent external tests found synchronous official deadline failures, one relaxed transfer success, and partial native-clock fast-layer success on fresh seeds; always-start-strong review returned too late to help. Neither is a general-agent leaderboard result. No action outside the isolated local sandboxes is enabled.

A follow-up should use a genuinely compositional, naturally multi-step, independently authored task family and test whether **selective** full-budget reasoning improves quality over the same fast-only policy while avoiding needless model calls compared with always-strong. Keep local safe input proof, shared perception and current-version cancellation; use native scoring/budgets, new preregistered tasks, and complete failures. [One bounded next direction](deadline_lab/README.md#next-single-falsifiable-direction-selective-full-strength-planning-in-a-naturally-long-task). Neither an easier timer nor a forced thinking cut should be described as a win.

**Original project: Instarmony-Official and FoveaFinch contributors.** Distributed under [Apache-2.0](LICENSE); see [NOTICE](NOTICE) and [third-party attributions](THIRD_PARTY.md). This lab does not access or embed a private product workspace. Contributions: [CONTRIBUTING.md](CONTRIBUTING.md). Local safety: [SECURITY.md](SECURITY.md). Models are separately licensed by their publishers; they are not included in this repository.
