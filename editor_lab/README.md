# Lab 010 · A real editor exposes the planning gap

**Question:** with the same fast, visible-pixel executor, does a correct multi-step plan fix failures that local reactions cannot? This is an engineering diagnostic, not a human-vs-AI ranking or a Skydive comparison.

We use independently authored [JS Paint v1.1.0](https://github.com/1j01/jspaint/tree/bd7ae78e33405b1b0632a9c6e6aeb5afc96575fa) (MIT, commit `bd7ae78e33405b1b0632a9c6e6aeb5afc96575fa`), the actual desktop-style editor served locally, in a fresh 1024×768 Chrome context. This is **not native OS-wide control** or a custom simulated task environment. The user-visible task is prepare a geometric asset to exactly match a displayed reference, then export PNG. Eight procedural synthetic tasks cover whole orientation, palette and corner/interior trim combinations. The input and reference images are available to both policies. Applying a wrong trim can irreversibly discard the required region of the disposable fixture.

Both see the actual rendered editor screenshot and target reference. They do not receive DOM, accessibility tree, internal editor functions, original generation transforms, hidden state or an expected answer. The trusted sandbox bootstrap loads only the original generated fixture, selects the classic light theme through normal UI, verifies observed initial RGB and then measures actions. The guard is local, not a general browser authorization system.

## Pre-registered paired diagnostic

[Protocol](PROTOCOL.md) · [registered task manifest](registration.json) · [frozen method hashes](freeze.json) · [author packet and plans](../docs/editor/author-plans.json). Tasks fixed at commit `935ce15`; methods and author plans fixed at `a33ccc1` before any actual paired outcome. Each policy has the same maximum seven editing macros, 120 input events and 45s execution time. Typed operations are rotations (90/180/270 degrees), horizontal/vertical flips, inversion, top-left trim by the native Image > Attributes size dialog, and exact-goal PNG save. This is a bounded editor-specific skill, not an unrestricted graphics agent.

- **A — reactive one-step optimizer:** considers all legal editing primitives and all attainable shrink sizes; predicts each immediate visible-RGB outcome, scores current distance to the target with a dimension penalty, and selects the best unseen strictly improving state. No compositional lookahead.
- **B — independently authored visible plan (oracle diagnostic):** an independent author received only the same actual starting screen, observed canvas and visible reference. It found an orientation/inversion and rectangle-retention sequence by exact pixel search, verified plans by an independent PIL replay, and froze all eight plans before the A/B trials. This is a correctness ceiling available from the visible goal, **not a measured LLM or human response**. Offline search was reported as about 257 ms algorithm-only across eight cases; author/tool/setup time is excluded, so this is not an agent end-to-end latency.

Both modes use the **same** guarded executor. Every admitted edit takes fresh actual RGB, checks an active allowed local origin/window and visible menu/radio/text anchors, emits ordinary coordinate clicks and keyboard input, and verifies the transformed raster byte for byte. Resize dimensions use visible OCR. Save As must display PNG and the current image must exactly match the target. Success is a real downloaded PNG, inspected after actual UI completion for exact format, dimensions and RGB pixels. File operations do not bypass the editor's editing workflow.

## All sixteen actual editor trials

| Frozen task | Reactive | Authored plan | Author edit macros |
|---|---:|---:|---:|
| T01 · orientation | ✓ | ✓ | 1 |
| T02 · top-left trim | ✓ | ✓ | 1 |
| T03 · orientation + palette | ✗ | ✓ | 2 |
| T04 · diagonal reflection | ✓ | ✓ | 2 |
| T05 · corner retain | ✗ | ✓ | 4 |
| T06 · corner/orientation/palette | ✗ | ✓ | 3 |
| T07 · interior/orientation/palette | ✗ | ✓ | 6 |
| T08 · interior reflection | ✗ | ✓ | 5 |
| **Exact real exported PNG** | **3/8** | **8/8** | **24** |

All 8 pairs began on identical actual observed source and target RGB. Both modes' 37 admitted real editing macros passed pixel-exact postconditions (13/13 reactive and 24/24 authored); no coverage, executor or export error was recorded. All five reactive failures held because no locally improving admissible primitive remained and did not export an incorrect PNG. This provides a concrete planning-margin diagnosis: **compositional lookahead matters in this domain**. It does not establish that a large neural model, rather than cheap exact symbolic search, is necessary.

| Measure | Reactive | Authored plan |
|---|---:|---:|
| Full exact-output success | 3/8 | 8/8 |
| First actual UI input p50 / p95 | 252.7 / 299.7 ms | 142.4 / 192.4 ms |
| Total actual task execution, all 8 | 15.85 s | 27.78 s |
| Separate browser setup, all 8 | 29.88 s | 29.66 s |
| Actual UI events | 94 | 179 |
| Verified edit macros | 13/13 | 24/24 |
| Stopped at a local optimum | 5 | 0 |

The paired study ran for 111.38s wall, including fresh browser startup/shutdown. B uses a pre-supplied plan; the first-input and actual UI execution clocks **exclude** author reasoning. A's shorter all-attempt time reflects five failed tasks, not equal-quality speed. On the three quality-matched successful cases, both modes executed four edits and 38 UI events; total measured UI execution was 6.30s / 6.20s, respectively, not evidence of a speedup. This local comparison makes no claim about API price or energy.

[Raw all 16 rows](../docs/editor/diagnostic-raw.json) · [paired metrics](../docs/editor/diagnostic-scored.json) · [all actual screenshots and PNGs](../docs/editor/diagnostic-evidence/) · [actual T07 local hold](../docs/editor/diagnostic-evidence/T07-reactive/final-visible-canvas.png) · [actual T07 authored output](../docs/editor/diagnostic-evidence/T07-author/actual-output.png). Fork the frozen inputs; do not select only the successful rows.

[![Actual planning-ceiling evidence card](../docs/editor/card.png)](../docs/editor/card.png)

## Coverage and negative evidence

The dev-only calibration exercised every one of the seven edit variants and a real exact PNG export. Keep the original failed calibration iterations: [v1](../docs/editor/dev-v1.json) held on a changed title gradient, [v2](../docs/editor/dev-v2.json) held on resize-handle pixels, [v3](../docs/editor/dev-v3.json) had a wrong save-format anchor, and [v4](../docs/editor/dev-v4.json) succeeded after explicitly correcting them before the frozen formal trials. The guard is scoped to this version, theme, viewport, integer scale, small generated art and ordinary controls. Unrecognized controls/raster are a boundary hold, not a broad robustness guarantee.

[25 real-app negative admission checks](../docs/editor/faults.json) rejected every invalid/stale/stopped/budget or incorrect-goal export request, with zero ordinary input events from rejected requests; a subsequent allowed invert produced two actual UI events and the predicted RGB. Network is restricted to the owned 127.0.0.1 origin, with service workers blocked. No user desktop, browser profile, clipboard, account, external website or OS-level input channel is used.

## Reproduce independently (Windows, no model)

The exact environment and versions are in [the environment manifest](../docs/editor/environment.json). The static upstream checkout is separately downloaded, unmodified, and ignored by Git. No browser package install or upstream Node build is required; installed Google Chrome is needed. Network is used only for dependency/source installation, not the editor experiment itself. Use a clean project virtual environment. The theme anchor guard intentionally holds if UI changes; don't disable it to make a new score.

~~~powershell
# From a clean local FoveaFinch checkout, install the actual pinned upstream.
git clone --depth 1 --branch v1.1.0 https://github.com/1j01/jspaint.git .tools/jspaint-v1.1.0
git -C .tools/jspaint-v1.1.0 rev-parse HEAD
# Expect bd7ae78e33405b1b0632a9c6e6aeb5afc96575fa
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install playwright==1.59.0 rapidocr==3.10.1 onnxruntime==1.31.1 opencv-python-headless==5.1.0.95 numpy==2.3.5 Pillow==12.2.0
.\.venv\Scripts\python.exe -c "from editor_lab.diagnostic import load; load(); print('frozen bytes verified')"
# Real seven-operation calibration and negative admission checks (new output dirs only).
New-Item -ItemType Directory -Force proof/editor-calibration
Copy-Item docs/editor/calibration-input.png proof/editor-calibration/input.png
.\.venv\Scripts\python.exe -m editor_lab.devtest
.\.venv\Scripts\python.exe -m editor_lab.faults
# Fresh actual 16 attempts; every outcome and intermediate screenshot is retained.
.\.venv\Scripts\python.exe -m editor_lab.diagnostic --run reproduction01
.\.venv\Scripts\python.exe -m editor_lab.score --input proof/editor-diagnostic/reproduction01/results.json --output proof/editor-diagnostic/reproduction01/scored.json
~~~

Use a new alphanumeric run label for each study; no previous data is overwritten. Calibration/fault utilities use fixed output dirs and are intended for a clean checkout. Frozen method/evidence bytes (including their original line endings) are preserved via .gitattributes to make the hashes portable. The source and third-party license remain upstream; original attribution accompanies the measured screenshots in [THIRD_PARTY.md](../THIRD_PARTY.md).

## Actual full-thinking planner follow-up (targeted, not blind)

The positive planning-margin result justified a separately frozen, bounded comparison on **T03 and T07**, two disclosed oracle-margin strata. [Registration](model-registration.json), committed before any real model request at `56a5b2c`. This is not a new holdout set or a test of arbitrary visual recognition. The real model receives the actual observed/reference RGB encoded as an exact 24px tile identity/pose/inversion grid. This task-specific, equality-preserving pixel decoder and the complete transition table are identically available in both modes; the author plans and diagnostic scores are **not** in the prompts.

Both modes use the same verified official Qwen3-8B-Q6_K local GGUF, llama.cpp b13741 Vulkan, 8192 context, up to **4096 output tokens including native thinking per call**, zero temperature, same macro and seven-call ceiling. Whole emits a sequence; direct can reason globally but emits one next editing macro per request and receives the actual updated pixels before subsequent requests. Each legal typed response executes guarded actual UI steps; there is no author fallback or goal-driven auto-correction. Both modes save only on an exact visible match. A separate generous 360s episode wall includes model waiting; the study ceiling is 1100s. No request starts unless its full 165s timeout can be afforded. Timeouts, poor proposals and missing pairs are retained.

The model artifact is optional and not in Git. With appropriate hardware and spare disk space, run `python -m compiler_lab.fetch_larger` (bounded resumable verified official downloads, ~6.7 GB weight; re-run if needed). Then run `python -m editor_lab.model_followup --run reproduction01` inside the same environment, followed by `python -m editor_lab.score --input proof/editor-model/reproduction01/results.json --output proof/editor-model/reproduction01/scored.json`. The local runtime verifies artifacts and uses an ephemeral key, terminates its own process on exit, and neither downloads weights during inference nor accesses a hosted model.

**Measured negative result:** the full-thinking T03 pair failed in both modes (0/1 actual each); three 4096-token requests per mode ended in length, with no final answer, no legal typed response and no real UI input. Whole task wall 236.64s vs direct 224.36s. Both T07 rows were explicitly not run under the frozen complete-pair budget rule. [Complete real model results, timing, limits and all failures](model-result.md).

To verify the archived screenshots, exact PNG file bytes, RGB postconditions and published scores without launching a browser, run `python -m editor_lab.verify_evidence diagnostic` and `python -m editor_lab.verify_evidence model`. The actual archives reproduce all 16 diagnostic rows, 11 exact exports and 37 verified macro screenshots, plus the two attempted model rows and two explicit unrun rows.
