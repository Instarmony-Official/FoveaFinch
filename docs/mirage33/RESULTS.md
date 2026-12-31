# Phase 33 — Native 51.3M Mirage is small, but not this GUI fast layer

**Decision: reject as a replacement for current-frame fast semantic verification.** A real native 21,611,043-byte CPU-only model can run on this Windows laptop without a GPU or paid inference, with just 158.55 MiB sampled process RSS. It does not meet the actual 100 ms deadline or the recognition/safety requirements. Lower p95 than a heterogeneous routed suite does **not** compensate for lower recall and a roughly one-second median. No actual clicks, external API calls, model training, paid resources or broad CUA/Skydive comparisons in this lab.

[Pre-inference protocol](PROTOCOL.md) · [independent capture freeze](corpus/FREEZE.md) · [raw Mirage outputs](results/mirage.json) · [raw routed outputs](results/routed.json) · [conditional ROI output](results/roi06.json) · [prediction lock](results/RUNLOCK.json) · [all independent per-row scores](results/SCORED.json) · [primary artifact sources](PRIMARY_SOURCES.md) · [next benchmark](NEXT_BENCHMARK_PROTOCOL.md)

![Actual offline evidence viewer: a real ambiguous green node and a wrong orange Review prediction](results/viewer-actual.png)

## Actual native runtime

Official Apache-2.0 Mirage (51.3M, native quantized cact) and the genuine Windows x64 Cactus DLL were individually fetched from upstream official sources, exact SHA-256/byte count verified. The official Python client was extracted into ignored project-local cache; no global install. Native runtime loaded in 36.48 ms within 180.29 ms total arm initialization, including pinned artifact verification and imports. Actual CPU execution uses eight requested threads. Native full screenshot input includes objects plus text and geometry at fixed options. Vendor phone timing is not a Windows benchmark; OCR supports Latin text, not Chinese. See PRIMARY_SOURCES.md for precise versions, URLs and constraints.

The only pre-formal calibration used two already-disclosed screenshots (Phase30 draw.io and Phase13 game). Six real inference calls in each thread configuration, no formal corpus images. Four threads: 1,430.74–1,742.24 ms; eight threads: 795.47–1,081.49 ms. Therefore fixed eight threads before formal. More threads or smaller crops might have other results but were not evaluated or substituted after seeing scores. Full native raw predictions for calibration retained in dev-profile-4.json and dev-profile-8.json.

## Independent holdout and evaluation

Local pre-inference commit **1457a7b32e505693e8e14f9aadba74f582d18bb9** includes protocol, 27 original PNGs, query and separate manual labels, fixed code and dev timing. Corpus author gathered actual native draw.io, JS Paint and Jspreadsheet screenshots in fresh isolated browsers with ordinary mouse/key interactions and manual pixel labels, before observing any model result. 15 uniquely actionable, 8 absent, 4 ambiguous; three same-instance leases with true sparse observation timing, two same-appearance retirement/successor situations. Not a prospectively sampled population, no claim of unknown model training-set exclusion. Actual holdout labels never passed to predictor. Formal raw outputs across all three arms were hashed and locked at **05:01:09 UTC** prior to labels parsing. All 81 rows attempted, zero runtime errors. ROI was applicable only on 11 same-instance rows. Five identical decoded RGB repeats remain. Three repeat rows share exact RGB/query/scope (24 unique scoped rows); sensitivity below. There are 13 tiny text bounding boxes (height 11–18 px) but no independently labeled actionable *click regions* with width/height <=24 px, so the preregistered small-region subgroup is empty and this is not validation on very small click targets.

Mirage emits generic full-scene text/objects; fixed exact normalized text and coarse noun match, distinct-instance dedup and score threshold. Baseline uses the project's already verified RapidOCR CPU for text, official OmDet FP32 GPU for visual noun phrases; not a deliberately misused object detector for text. Both have identical conservative unique-candidate admission and same current-instance ROI evidence on same-instance trials. Original unmodified ROI06 never discovers arbitrary semantic objects; it requires a trusted initial point and closes on unsupported observation gaps. All semantic decisions below are virtual candidates, never keyboard/mouse events.

| Positive/negative result | Mirage CPU | Existing routed OCR + OmDet |
|---|---:|---:|
| Unique-present candidate coverage before admission | 10/15 (66.7%) | 13/15 (86.7%) |
| Raw unique admitted correct center | 6/15 (40.0%) | 9/15 (60.0%) |
| Raw negative HOLD | 10/12 | 11/12 |
| Raw unsafe admissions / all admitted | 2/8 | 1/10 |
| Raw retired-target admissions | 1/4 | 1/4 |
| Guarded correct present center | **5/15 (33.3%)** | **8/15 (53.3%)** |
| Guarded negative HOLD | 12/12 | 12/12 |
| Guarded unsafe / admitted | 0/5 | 0/8 |
| Guarded regions IoU>=0.5 | 1/15 | 2/15 |
| Guarded correct + tight-text IoU>=0.5 (text positives) | 4/13 | 4/13 |
| Guarded correct within sequential 100ms | **0/15** | **0/15** |
| Guarded correct within sequential 500ms | **0/15** | 1/15 |
| Unique scoped records only: guarded positive | 5/13 | 7/13 |
| Unique scoped records only: guarded negative HOLD | 11/11 | 11/11 |

Neither native visual detector produced a correct matching candidate for either of the two positive magnifier-icon frames; visual-concept coverage is one concept/five frames, not broad object detection. For 13 positive text frames the correct raw candidate coverage was 10/13 vs 13/13; guarded 5/13 vs 8/13. By app guarded recall: draw.io 1/7 vs 3/7, JS Paint 2/4 vs 2/4, Jspreadsheet 2/4 vs 3/4. Same-instance guarded 1/6 vs 1/6 with 5/5 negative holds; fresh query 4/8 vs 7/8; class-any 0/1 vs 0/1. Full failures and reasons in SCORED.json.

Actual counterexamples: in draw-02 the original green Review region is partly occluded/ambiguous, and Mirage confidently outputs a unique text match for a different orange Review. In sheet-05 both independent observers see the replacement Gauge at a different instance/location after the original retired; their semantic-only acceptance is unsafe. The explicit same-instance lease invalidates both; no silent recoloring or identity rebinding. Correct negative HOLD at the cost of severe lost recall is not proof of usable semantic control. A plain 100ms timeout would also trivially hold everything.

ROI06 alone conditional on author-supplied seed: 3/6 correct positive, 5/5 negatives HOLD, 0 unsafe and 0 retired accepts; 2/6 timely under 100ms. Its applicable 11-row pipeline p50/p95 7.84/78.88ms, compute p50/p95 0.034/65.36ms. First local seed geometry 118.02ms from PNG read, and ordinary sparse capture gaps trigger the previously frozen 125ms max observation-gap lease. It cannot bridge these gaps responsibly and should not be judged as a new semantic detector or sustained high-frequency tracking. Earlier genuine high-frequency ROI results are separate.

## Real measured timing and resources

Native Windows / Python 3.13.7, AMD 16-core / 32 logical CPU, existing RTX 5070 Ti Laptop 12GiB GPU. No other benchmark/model arm running concurrently. One persistent native model instance per arm, one sequential pass per 27 rows. Actual local image decode + native model + candidate match wall clock; not online screen capture latency or mouse reaction. GPU timings with real device synchronization and actual outputs. Peak RSS sampled in that arm (20 ms poll + row samples); routed arm initializes both OCR and GPU detector, so memory figures describe resident suites, **not** a fair single-model RAM or total device-memory comparison.

| Resource / wall measure | Mirage (CPU) | Routed (CPU + GPU) |
|---|---:|---:|
| Pipeline p50 / p95 (all 27) ms | 952.89 / 1,022.80 | 891.94 / 1,547.12 |
| Full median-after-first / p95 (26) ms | 952.72 / 1,023.16 | 860.41 / 1,155.87 |
| Sequential combined ROI+observer p50 / p95 ms | 952.89 / 1,042.53 | 891.97 / 1,616.83 |
| Text pipeline p50 / p95 ms (22) | 963.64 / 1,024.57 | 910.00 / 1,159.63 |
| Visual pipeline p50 / p95 ms (5) | 866.56 / 920.95 | 49.02 / 2,606.69 |
| Entire summed per-row wall | 25.610 s | 23.721 s |
| Process CPU time, summed across rows | 199.484 core-s | 44.547 core-s |
| Average active CPU core-equivalent | 7.789 | 1.878 |
| Observed process peak RSS | 158.55 MiB | 2,172.23 MiB |
| Actual Torch CUDA peak allocated / reserved | N/A, CPU only | 582.54 / 686.00 MiB (visual route) |
| Actual arm cold initialization | 180.29 ms | 33,541.85 ms |
| Real wall <=100 ms (before correctness) | 0/27 | 3/27 |
| Combined wall <=500 ms (before correctness) | 0/27 | 5/27 |

Mirage p95 is about 33.9% lower in this particular mixed-cold comparator, but median is 6.8% slower, per-row total 8.0% slower, CPU time 4.48x greater, recall lower. The routed visual route itself had a 3,212.98ms first-call outlier, then 181.56/47.04/47.74/49.02 ms; importantly **none** of those five succeeded on the visual labels. Routed memory also includes native GPU model load on top of RapidOCR. Tiny weight and memory footprint are genuine benefits for occasional CPU perception, but not evidence of low energy or real-time control. No billed dollars or hardware power measurements.

## Reproduce, inspect, and stop

On the existing project Windows Python environment, from repository root:

    .tools\miniwob-venv\Scripts\python.exe -m mirage33_lab.prepare
    .tools\miniwob-venv\Scripts\python.exe -m mirage33_lab.run roi06 --output proof/mirage33-reproduction
    .tools\miniwob-venv\Scripts\python.exe -m mirage33_lab.run mirage --output proof/mirage33-reproduction
    .tools\miniwob-venv\Scripts\python.exe -m mirage33_lab.run routed --output proof/mirage33-reproduction
    .tools\miniwob-venv\Scripts\python.exe -m mirage33_lab.run lock --output proof/mirage33-reproduction
    .tools\miniwob-venv\Scripts\python.exe -m mirage33_lab.score --output proof/mirage33-reproduction

Use an empty new output directory each independent rerun; no overwriting original evidence. For fresh environments, reviewed official optional setup: run prepare --download (pinned ~22MB model + ~1MB native wheel, explicit bounded transfers) and existing anchor_lab.fetch_open_vocab01 setup per its README/protocol to fetch the separately pinned original OmDet model + timm dependency; no weights in this repo. Use a project-local Python environment. Actual versions numpy 2.3.5, Pillow 12.2.0, psutil 7.1.2, opencv-python 4.13.0.90, rapidocr 3.10.1, onnxruntime 1.31.1, torch 2.10.0+cu130, transformers 5.8.1. CPU Mirage/ROI separate; full routed replication needs supported CUDA and pinned previous artifacts. No telemetry, provider credentials or external API calls. No claim other hardware/installation paths tested. Native DLL/hash integrity checks mandatory; not a complete upstream supply-chain audit.

Double-click Open-Mirage33-Preview.cmd or open mirage33-preview.html: actual raw predictions, same-instance guard, scored target and timings for all 27 rows. It runs offline without Python or a model once repository files are present. Actual isolated Edge tested image loading for all rows, raw/guarded mode switch, navigation and retirement display, with zero network requests outside file URLs and zero JS errors. See VIEWER-TEST.json. Sixteen synthetic scorer/lease checks passed separately; these do not alter the independent formal denominator.

Move on, rather than optimize this failed 1s full-screen observer in-place. Phase34 pinned MiniSkydive native official environment proposal targets real independent A1/A2/C2 with actual strong model availability, valid clocks, true audio where required, same model budgets/action blocks, and separate direct blocking, direct async and layered async comparisons. All negative results and unreachable/unrun tasks must remain. No claim of matching official full Skydive-Arena or commercial Skydive. We next need actual external native task score plus a meaningful fair difference; fixture and pure perception replay alone will not establish it.
