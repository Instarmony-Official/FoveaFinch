# Lab 005 · Field Desk

**Review once. React continuously.** A standalone, real-browser continuation of Labs 002–004. The earlier dynamic lab used simulation time; this version has a live Canvas gallery, actual browser wall clocks and in-page pointer events. It demonstrates the combination of a globally constrained mission and a continuously reactive local executor; it does **not** establish arbitrary-website or OS-level competence.

## Open it

- **No backend:** open [index.html](index.html) locally. A manually supplied example is visible and editable. Inspect the actual ordered contract, click **Confirm & arm**, and watch the scene. The first preferred specimen can withdraw, a red badge prohibits a texture, and the light gate jumps. The camera repairs the remaining plan without calling a language model. The glyphs have randomised lanes and motion for each seed.
- **Local proposal backend:** from the repository root (existing local model environment), run `python -m fielddesk.serve --backend transformers`, open http://127.0.0.1:8791/, select the local model from the menu and click **Propose**. It compiles the natural-language instruction using the frozen Lab 004 direct prompt. Inspect/edit its JSON, then confirm. The preview keeps moving while the proposal is pending. Manual mode is always available.
- **Optional larger model:** after the pinned official 8B GGUF + portable Vulkan runtime are downloaded and verified via `python -m compiler_lab.fetch_larger`, run `python -m fielddesk.serve --backend llama`. One loopback-only, per-process authenticated runtime is started lazily and stopped when the server is closed normally. This is a local thinking model, not a remote API. Expect initial load and variable latency. It is not automatically trusted.
- **Stop:** Escape, Stop, edit goal/draft, change mode/backend, blur, hidden tab, offline, or 22-second mission deadline disarms. A new confirmation is required. No external sites or OS cursor are controlled. Export log writes a local JSON file. Ctrl+C closes the local server.
- Choose `?seed=271&scenario=0` (scenario 0–11), or reload to start a new field schedule. Both comparison modes are real execution policies, not replay tracks.

The proposal backend input is constrained text. The proposal is a typed JSON document, not executable code or an instruction to use arbitrary tools. The executor accepts only a reviewed, feasible `execute` contract, 1–4 ordered shape/texture slots with optional adjacent-texture prohibition. It detects rendered silhouettes, texture pigment and visible red rule badges; the only actuation is an in-page camera pointer event. Local planning enumerates finite feasible remaining assignments; this is deterministic symbolic logic, not an unconstrained LLM making rapid decisions. It requires the gallery's visual vocabulary and does not generalize to arbitrary UI without new perception/action capabilities.

## Larger local model: a real, negative comparison

The predeclared follow-up on the same 10 serial cases from Lab 004 completed on the RTX 5070 Ti Laptop with official Qwen3-8B Q6_K, llama.cpp b13741 Vulkan, greedy thinking requested, 1,024 output-token budget, no hosted inference. The official 6,725,899,040-byte weight SHA256 matched; the two prior bounded failed download attempts and final resumed success remain documented. Cold runtime initialization 13.09s, separate warmup 8.44s. Prior 4B runs were BF16/Transformers; **runtime, quantization, thinking and output budgets differ**. The ten labels had already been published before this run, which is a prespecified follow-up, **not a new blind evaluation**.

| Same 10 instructions | Exact (of 10) | Exact executable (of 8) | Execute coverage (of 8) | Calls | Input/output tokens | Serial p50/p95 |
|---|---:|---:|---:|---:|---:|---:|
| 4B direct | 3 | 2 | 5 | 10 | 7,056 / 255 | 18.86 / 26.99s |
| 4B independent review | 4 | 3 | 6 | 25 | 19,544 / 650 | 45.85 / 96.33s |
| 4B decomposition | 5 | 4 | 7 | 24 | 11,082 / 430 | 30.40 / 46.48s |
| 8B direct, thinking | 3 | 3 | 3 | 10 | 7,056 / 8,811 | 22.40 / 24.68s |

The larger configuration produced three correct executable contracts and seven unusable outputs; six reached the token-length limit. It did not produce a wrong executable contract on this subset, but its coverage fell badly and it correctly handled neither of the two non-executable cases. Its 3/3 precision is not three steps toward a safe autonomous agent. This is evidence about the measured thinking budget and runtime, **not evidence that 8B is intrinsically inferior to 4B**, nor that a larger model should have its thinking truncated. Future experiments should freeze new tasks and give the stronger model a reasonable native reasoning budget, then account for all latency/tokens. No further tuning or rerunning these disclosed ten.

[Unscored raw output frozen before scoring](../docs/fielddesk/larger-subset-unscored.json) · [paired scored subset](../docs/fielddesk/larger-subset-scored.json) · [separate real smoke](../docs/fielddesk/larger-smoke.json).

## Why confirmation?

Lab 004 demonstrated systematic misunderstanding despite well-formed JSON. Lab 005 deliberately does not grant automatically generated contracts authority. A reviewer can approve, correct or reject a proposed contract; a future reliable high-level system could meet a stronger automatic authorization threshold, but that has not been demonstrated. The local executor never blocks each shutter event on a model call. Model latency, review latency and reactive latency are separate costs.

[Protocol and metrics](PROTOCOL.md). Dependencies already used by Labs 001–004: Playwright + installed Chrome (or `FOVEA_BROWSER=msedge`), Python; FFmpeg only for recording. Run comparative tests in a private headless context, not on your open desktop browser.

## Real browser execution result

**All 24 comparison trials completed, 72/72 admitted exposures legal.** Both modes ran the same 12 seeded missions in an isolated real Chrome browser. No model was called during this comparison; the high-level typed contract was supplied and confirmed. The field changes and visual acknowledgements are painted by the private renderer; action decisions consume RGBA pixels only.

| Measure | Adaptive + scoped repair | Fixed 60 Hz + full suffix repair |
|---|---:|---:|
| Exact missions | 12/12 | 12/12 |
| Illegal / all actual inputs | 0/36 | 0/36 |
| Full-frame reads | **1,656** | 3,292 |
| Reads per active second | **35.18** | 60.44 |
| Observer wall time (sum, not energy) | 1.768 s | 3.969 s |
| All 12 active elapsed time | 47.075 s | 54.472 s |
| Mission latency p50 / p95 | 3.56 / 4.86 s | 4.45 / 6.54 s |
| Rendered opportunity → input p50 / p95 | 38.8 / **106.5** ms | 42.85 / **64.2** ms |
| Changed rendered state → observed p50 / p95 | 20.9 / **66.8** ms | 4.2 / **12.6** ms |
| Frame age at authorized pointer input p50 / p95 | 1.4 / 2.5 ms | 1.5 / 7.4 ms |

Adaptive needs **49.7% fewer full reads overall**, 41.8% fewer per unit active time, and 13.6% shorter total mission time here. It does **not** dominate at the tail: fixed 60Hz reacts to sudden state changes faster, and its opportunity-input p95 is better. The two modes may choose different allowed textures when a scope repair has alternatives, affecting duration. The opportunity clock begins when the rendered target enters the scoring band; it may precede readiness of the current slot and is not pure compute latency. Change lag includes only qualifying observed changes during each mission (adaptive n=31, fixed n=29); it is not a count of all possible changes. This is a measured architecture/cadence tradeoff, not a claim of energy savings, general intelligence, or superiority to Skydive.

All **36/36 adverse UI/transport trials passed**, across 4 repetitions of Escape, Stop, instruction edit, draft edit, injected blur, actual browser offline, injected hidden-tab notification, injected delayed proposal after Stop, injected malformed proposal. The last two are deliberately stubbed negative tests, not model evaluations. The safety contract stops inputs, not necessarily already-running model inference in the local server; an abandoned inference may finish, and the one-request lock prevents a queue from spawning. The early development harness failed because Chrome's strict CSP rejected Playwright's string-evaluation waiter. We preserved those errors and changed only the harness to ordinary polling rather than weakening CSP. The initial independent development seed also revealed headless rendering above 150 Hz, so the practical 60 Hz comparator was registered before the 12 comparison seeds.

[All real browser trial data](../docs/fielddesk/browser-comparison.json) · [summary and matched pairs](../docs/fielddesk/summary.json) · [all injected fault results](../docs/fielddesk/faults.json) · [evidence card](../docs/fielddesk/card.svg).

~~~powershell
# Each command starts its own temporary loopback-only manual test server.
python -m fielddesk.test_browser file
python -m fielddesk.test_browser compare
python -m fielddesk.test_browser faults
python -m fielddesk.summarize
# Optional actual larger-model proposal recording, not a benchmark:
python -m fielddesk.capture --backend llama
~~~

The isolated comparison is real browser time, not the earlier gallery's virtual clock. The smaller actuator reports 0 model tokens by design because the confirmed contract is already present; end-to-end user cost includes producing and reviewing that contract.


## Actual model-to-review browser recording

[59.92-second uncut live screen recording](../docs/fielddesk/fielddesk-full.mp4) · [15.24-second normal-speed Chinese-caption highlights (waiting explicitly omitted)](../docs/fielddesk/fielddesk-highlights.mp4) · [actual recorded log](../docs/fielddesk/recorded-run.json) · [exact cut list](../docs/fielddesk/edit.json).

This independent recording demonstrates a **failed** genuine 8B proposal: 48.17 s browser round trip, of which 21.34 s was generation, 713 input / 1,024 output tokens, finish reason length, empty final output and null executable contract. The earlier recorded UI displayed a local "clarify" placeholder for the empty result; this was not a model decision. The reviewer (Playwright acting as a human operator) visibly entered the known example contract and confirmed. The same actual pixel loop then made 3/3 lawful exposures in about 3.46 s. Thus the film proves local model integration, a fail-closed review boundary, and real reactive execution; **not** successful autonomous understanding by 8B. To make the distinction even clearer in the current code, a missing proposal now displays an explicitly invalid placeholder, with an additional [negative regression](../docs/fielddesk/null-proposal.json).

The full video is uncut and silent; the short video uses actual recordings at the original speed with a labeled wait deletion. The recording is a different run from the 24 performance comparisons.
