# Lab 006 · Garden Dispatch — resource-aware local missions

A new task family distinct from photography. A fictional task board has eight shuffled cards, visible cost, value, category, availability and remaining energy. The operator spells out a mission (how many, resource reserve, allowed categories, required IDs, order, objective). A real local model proposes a typed contract; an explicit reviewer can approve/edit it. No automatic authorization of uncertain intent.

Open [index.html](index.html) locally to try the manually specified example without a GPU. Run `python -m dispatch_lab.serve --backend llama` from the repository root, and open **http://127.0.0.1:8793/**, for the actual optional local 8B proposal and direct-per-step mode. It uses the verified official GGUF/portable runtime from prior labs, no remote API or download during inference. The model is loaded lazily; Ctrl+C shuts down the owned runtime. The page accepts only in-page camera/board pointer events, not OS mouse or real web services. Escape, Stop, editing, blur/offline/hidden or deadline holds motion; reset reloads a new sandbox board.

## A less truncated model, on a genuinely new task set

Independent author froze twelve brand-new bilingual instructions plus eight-card fictional fixtures (8 executable, 2 clarify, 2 reject). [Freeze hashes & predeclared browser selection](freeze.json) · [protocol](PROTOCOL.md). The 8B runtime used 8,192 context and up to **4,096 output tokens including native thinking**, no forced truncation of the reasoning budget beyond that output limit. One request per instruction. The 4B non-thinking reference used the same direct prompt and new instructions, 128 output tokens, different runtime/quantization/thinking settings. No scoring or tuning before raw outputs were committed.

| All 12 new instructions | 8B Q6_K Vulkan thinking | 4B BF16 Transformers direct |
|---|---:|---:|
| Exact normalized final contract/outcome | **8/12** | 5/12 |
| Exact executable (of 8) | **6/8** | 2/8 |
| Executable coverage | 6/8 | 4/8 |
| Precision among predicted execute | 6/6 | 2/4 |
| Correct clarify / reject | 1/2 · 1/2 | 2/2 · 1/2 |
| Erroneous execute on non-executable | 0/4 | 0/4 |
| Logical model calls | 12 | 12 |
| Prompt / completion tokens | 7,178 / 13,889 | 7,178 / 338 |
| Request total elapsed | 275.41 s | 20.60 s |
| Latency p50 / p95 | 10.96 / 73.83 s | 2.05 / 2.19 s |
| Length exhaustion | 2/12 | 0/12 |

8B runtime initialization 5.56s and separate warmup 4.48s (full compile experiment 290.43s including verification/initialization); 4B initialization 50.73s and warmup 5.19s (76.53s total). This is positive evidence for the measured stronger-thinking configuration on this new small domain, **not a clean parameter-count comparison**. Four 8B outputs remained invalid, including two budget-limited outputs. The higher precision in executable output does not justify automatically arming a user task; 6/8 executable coverage and 2/4 correct non-executable outcomes are still insufficient. It also costs substantially more output tokens and wait time.

[All 8B raw generations](../docs/dispatch/8b-unscored.json) · [all 4B raw generations](../docs/dispatch/4b-unscored.json) · [scored comparison](../docs/dispatch/compiler-scored.json).

## Cross-task execution experiment

The separate [browser measurement supplement](BROWSER_PROTOCOL.md) predeclares six cases and their paired actual-model contracts. The same unmodified initial 8B output is attributed to both modes. Two of those six outputs were non-executable; they cannot start either mode and remain failures, not silently replaced.

- **Sparse / local finite search:** deterministic remaining assignment enumeration using only the painted board observations. It chooses a feasible objective-ranked suffix and repairs on visible changes, without a model every click. It is a transparent finite resource-scheduling skill, not a general-purpose model.
- **Direct / model per step:** the same full-budget 8B sees the same current pixel-derived fields and contract and reasons about each next card. The common verifier can block infeasible/stale choices; it does not choose a replacement for the direct model.
- Both use glyph-based pixel OCR, shuffled card positions, same shared constraints, 60Hz observation deadlines, 700ms visible cooldown, real browser clocks, independent fixture changes after first action, and strict version/freshness guards. The world owns the event schedule and grades actual clicks independently. No hidden fixture fields, future changes or evaluation labels enter the model or policy.
- Initial compiler latency/tokens are counted for both. A separate manual reference-contract run verifies lower-level execution only and is never included in model pipeline success. Full raw outcomes and actual uncut D01 pair will follow the comparative run.

The initial **developer smoke** (separate synthetic board and manual contract) ran actual Chrome: 3/3 physical actions, cost 4, value 11, reserve 6, withdrawal and price change observed. [Developer smoke log](../docs/dispatch/developer-smoke.json). No claim of broader autonomy or superiority to Skydive; this detects a concrete tradeoff between high-level reasoning quality and per-action cost.
