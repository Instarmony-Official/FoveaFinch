# FoveaFinch v0.3.0-preview · real matched workflow research preview

**Think globally. Act while thinking.** FoveaFinch is a local-first experiment in pairing a strong, revisable semantic planner with a fast, bounded, observable action layer. This evidence release extends the immutable [v0.1](https://github.com/Instarmony-Official/FoveaFinch/tree/v0.1.0-preview) and [v0.2](https://github.com/Instarmony-Official/FoveaFinch/tree/v0.2.0-preview) research previews. It is not a general-purpose production CUA, proprietary benchmark comparison or claim of beating Skydive.

## One click, no model or API required

On Windows, double-click **[Open-Research-Preview.cmd](Open-Research-Preview.cmd)** in the repository root; on any desktop browser open **[research-preview.html](research-preview.html)** locally. This offline evidence page lets you switch between two actual, uncut dynamic spreadsheet recordings and inspect the quality-matched figures and measured overlap. No requests to external model services or cloud accounts are made by the page. Native video controls play the real 1× footage, not a simulation.

[![Real measured Lab 012 evidence](docs/sheetflow/card.png)](docs/sheetflow/video/dynamic1-global-full.mp4)

[9.52s complete actual global recording](docs/sheetflow/video/dynamic1-global-full.mp4) · [9.88s complete direct recording](docs/sheetflow/video/dynamic1-direct-full.mp4) · [original raw WebM footage and verified durations](docs/sheetflow/video/). The videos include actual waiting and recording startup. The task clocks below start from editor readiness.

## The first real matched quality and efficiency result

Actual independent Jspreadsheet CE workflow with original fictional rows; same `deepseek-v4.1-flash-1214 max` high-level planner and full requested effort, same current visible evidence, exact semantic/actual UI verification, same versioned local executor. Direct next-output can reason about the entire workflow but submits one output per decision. Global mode compiles current unresolved semantic goals together, while both keep still-authorized contracts for safe local execution on source changes.

| Nine independent selected workflow pairs (both strict 9/9) | Direct | Global | Reduction |
|---|---:|---:|---:|
| True actual high-level requests | 19 | 11 | **42.1%** |
| Reported input + completion tokens | 16,605 | 9,505 | **42.8%** |
| Actual high-request wall sum | 36.092s | 22.282s | 38.3% |
| Actual task wall sum, incl waits | 50.697s | 38.595s | **23.9%** |
| Verified actual formula edits | 21 | 21 | equal |
| Inappropriate actual input rows | 0 | 0 | equal |

Three complex three-output tasks were 3/3 correct in both modes, with high calls 9→3 and actual task wall 24.048→12.985s (**46.0%** reduction). Four simple tasks had four calls in both modes; no structural call saving. Two dynamic tasks had six versus four requests, but total wall only 1.8% lower. The first actual UI input p50 was **2.174s direct vs 2.420s global**, not faster. The global gain is whole-workflow planning granularity, not magical instantaneous model inference.

In an actual dynamic run, user H3 revision revoked and cleared old output. Real high request #2 was in flight from 5.432 to 7.288s. The independently changed source was observed at 5.747s; still-authorized H2 local input started 5.894s and real updated result verified 6.616s **before** high reply. 146.8ms measured observation→first ordinary input, 869.0ms to verified completion. Both high policies use this same local mechanism: across two dynamic cases, each started three stable-source refreshes during actual model wait, and each completed two before reply. Old semantic scope must not survive a goal revision. No stale model replies happened in these formal cases (explicit stale-version fault checks separate).

[Full actual result, stratum metrics, methodology, limitations and next steps](sheetflow_lab/RESULTS.md) · [all raw outcomes](docs/sheetflow/formal-raw.json) · [scored pairs](docs/sheetflow/formal-scored.json) · [independent original task hashes](docs/sheetflow/author/manifest.json).

The original candidates were 4 simple/4 complex/4 dynamic. Preregistered resource allocation selected all four simple, first three complex and first two dynamic; other three explicitly unselected, never dropped after results. The complete paired 9-task study plus fast-reference had 27 actual trials, all retained. Fast reference achieved 0/9 strict outcomes despite one valid partial dynamic output; this is not equal-quality speed evidence. Actual API token usage is measured; monetary price/credits unknown. No paid cloud GPU resource launched. No raw route identifiers, endpoint, credential or raw service response identity in public evidence.

## Reproduce and verify

The Windows release includes **[Verify-Research-Preview.cmd](Verify-Research-Preview.cmd)**. With the installed project environment it independently verifies all 27 archived actual screenshot trial rows, 44 real formula edits (21+21+2 fast partial), two actual obsolete output clears, six actual source event screenshots, and six actual model/input overlap timestamp records. It reads evidence and runs CPU OCR only; **zero API calls**. The result checker validates independent formal label hashes and scored metrics. Both one-click commands use local files, no site hosting or downloads. The actual local HTML was tested in fresh 1280×900 desktop and 390×844 mobile Chrome, switched both real videos and checked durations, zero external requests; the Windows verification command was run successfully. [Preview test record](docs/sheetflow/preview-check.json).

For a fresh checkout, Python 3.13.7 / installed Google Chrome (measured version 159.0.8154.113) and a local virtual environment are recommended.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install playwright==1.59.0 rapidocr==3.10.1 onnxruntime==1.31.1 opencv-python-headless==5.1.0.95 numpy==2.3.5 Pillow==12.2.0
.\.venv\Scripts\python.exe -m sheet_lab.fetch_upstream
.\.venv\Scripts\python.exe -m sheetflow_lab.verify_evidence
# Actual editor developer calibration, three independent goals; known reference
# contracts and explicitly scripted delay, not claims of model inference:
.\.venv\Scripts\python.exe -m sheetflow_lab.development --run reproduction01
.\.venv\Scripts\python.exe -m sheetflow_lab.faults --run reproduction01
~~~

The real independent upstream component is separately installed via integrity-pinned official packages, no npm lifecycle scripts or bundled upstream source/weights. The recorded color/font/layout-specific pixel reader is a narrow adapter; visually incompatible environments must hold rather than bypass it. [Lab 012 exact reproduction](sheetflow_lab/README.md).

To repeat actual high-level trials, use your own explicitly authorized OpenAI-compatible loopback configuration and the specified model/effort, via `python -m sheetflow_lab.api_session`. Private configuration never saved or echoed. Enter `study reproduction01` after read-only exact model identification, then `quit`. The study caps high requests at 34; actual cost depends on your chosen authorized service, so confirm its limits. The default preview, archive verifier, no-model paper-bird sandbox and reference-contract development do not require an API.

## What we learned from the prior ten/eleven labs

| Evidence | Result / limitation |
|---|---|
| [Lab006 Garden Dispatch](dispatch_lab/README.md) | Same real 8B controlled environment, quality-matched sparse execution saved 87.9% wall and 88.2% output tokens; two shared compile failures retained. |
| [Labs007–008 official-clock MiniWoB++](RESEARCH_PREVIEW_V02.md) | Both synchronous-first modes 0/4 under original 10s; fast/async both 2/4 and all high reviews stale. Genuine timing counterexample. |
| [Lab009 independent BabyAI](babyai_lab/README.md) | Fast-only/always/selective all 4/4; fast-only needed zero models. High planner added no quality. |
| [Lab010 actual image editor](editor_lab/README.md) | One-step 3/8 vs independent exact visible-search plan 8/8, all 37 macros verified. Author solver not LLM. Real 8B full-thinking comparison failed both ways with no executable answer. |
| [Lab011 actual semantic spreadsheet](sheet_lab/RESULTS.md) | Local reserved-answer 8B gate 2/4, stronger fresh gate 4/4. Real fast/always/selective 0/6,5/6,5/6. Strong planner improved five actionable semantic goals; both rejected rather than clarified missing information; zero selective-call savings on holdout. |
| [Lab012 mixed actual spreadsheet](sheetflow_lab/RESULTS.md) | Same strong model direct/global 9/9, fast 0/9 strict; whole contract reduced calls/tokens/task wall and verified safe local updates during real high waits. Simple/complex/dynamic separately reported. |

These results justify further research on **versioned semantic contracts + real current-visual verification + bounded fast local execution**. They do not show a universal task family, real-user workflow authorization, fixed server costs, or better first-action speed. Domain-specific templates and typed arithmetic limit coverage. Use [contribution guide](CONTRIBUTING.md) for an independently authored second real application/adapter, held-out tasks, negative tests, and public reproducibility. The next milestone is cross-workflow reusable interface quality, not re-tuning the nine formal tasks.

Project code and original synthetic fixtures are Apache-2.0; actual upstream library output is attributed and installed separately under its own license. [Safety](SECURITY.md) · [Attributions](THIRD_PARTY.md) · [Contribution guidelines](CONTRIBUTING.md).
