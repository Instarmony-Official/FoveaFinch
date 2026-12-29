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
