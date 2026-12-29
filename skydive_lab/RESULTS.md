# Lab 013 — original real-time game practice: evidence and counterevidence

**A real independent dynamic-control milestone, but not a benchmark win.** Four frozen complete same-model title pairs ran through the original native practice clocks. Neither arm passed any formal game (0/4 vs 0/4). In a completely held-out native title, the continuing feedback controller acquired real partial progress while a second full max-model request was pending: Control Tower peak 9/10, final 5/10 (Time up), versus direct peak 2/10, final 0/10. The earlier separate development Mole trial independently passed 15/15; the formally repeated Mole persistent run failed. This is a fixed-cost action-bandwidth experiment, not proof of equal-quality or general game superiority.

[Open offline evidence preview](../skydive-preview.html) · [One-click Windows preview](../Open-Skydive-Preview.cmd) · [Frozen formal protocol](FORMAL.md) · [Complete raw result manifest](../docs/skydive/evidence/manifest.json) · [Independent visual audit](../docs/skydive/evidence/native-audit.json) · [Aggregate](../docs/skydive/evidence/aggregate.json).

## Most important result: active work during a real max-model request

[![Actual original Control Tower peak 9 of 10](../docs/skydive/control-tower-peak.png)](../docs/skydive/video/control-tower-pending-excerpt.mp4)

[Watch a **continuous 22s real original excerpt** during the second full request](../docs/skydive/video/control-tower-pending-excerpt.mp4). Source video PTS 151–173s; the native scoreboard increases from 3/10 to 8/10. A separate caption below the untouched game pixels explicitly marks the omitted earlier/later interval. No speed-up, no soundtrack, no simulated input/video. Original 4-minute raw WebM retained locally with its SHA-256 in the public manifest.

- First max-effort `deepseek-v4.1-flash-1214 max` request: **87.332s**, 2,081 reported input, 11,041 output tokens. It returned a generic moving-blue-region / visible-white-runway drag-pair selector ticket. First action at 89.201s; no action before the first valid contract. No game-specific action trajectory, solver, or internal object truth.
- Second genuine max request in flight **t=113.170–213.439s** (100.014s timed out, usage unknown); continuing first ticket's valid bounded feedback yielded **149 real ordinary drag dispatches during that request**. Complete native session 177 dispatches and 177 native steps. Capture-receipt→drag completion p95 **252.402ms** (multi-step ordinary pointer drag, not whole scene-response latency).
- The independent assessor reviewed the entire original 25fps raw video (6,178 decoded frames, 6,116 legible HUD candidates, 315 distinct text-mask variants), not game internals. There were eight native Landed +1 changes during the genuine pending interval, corresponding to native elapsed approximately 138–181s, at least ~24s inside the pending boundaries. The two clocks are not directly synchronized; conservative visible timer bounds are enough. Six increments occurred while the original ticket was still valid; two later arrivals can be consequences of routes already drawn before expiry, not evidence of executing an expired contract.
- Peak **9/10 at native remaining 0:59** (visible steps177, misses8). Later collisions and incomplete coverage of both plane colors reduced the original final to **5/10, 50% Time up, 177 steps, 12 misses**. No full pass. Direct ran the same native title (uncontrolled native instance), three actual max requests and one real ordinary drag, peak2/10, final0/10, 9 misses. The direct call/input ceiling makes this an intentionally resource-bounded control bandwidth comparison, not an unrestricted direct-quality win.

## Every formal native result (independent visible audit)

| Title | Direct peak → final | Persistent peak → final | Native pass |
|---|---:|---:|---|
| Mole Patrol | 3/15 → 3/15 (20% done) | 0/15 → 0/15 | neither |
| Table Tennis (score can reset) | 2/5 → 0/5 | 3/5 → 0/5 | neither |
| Marble Maze | 0/4 → 0/4 | 0/4 → 0/4 | neither |
| Control Tower | 2/10 → 0/10 | 9/10 → 5/10 (50% done) | neither |

See the [complete per-run table](../docs/skydive/evidence/formal-table.md) for native counted steps/misses, actual dispatches, individual call counts, known tokens, raw clocks, and latency. Native practice peak and final are different metrics; no averaged apples-and-oranges game score, and no conversion to official leaderboard points. All eight completed the original native 180s/240s time limits, no unrun pairs.

| Metric, four measured episodes per arm | Direct (one input per ticket) | Continuing feedback |
|---|---:|---:|
| Original native full passes | 0/4 | 0/4 |
| Actual max requests | 16 | 8 |
| Valid typed replies | 13/16 | 2/8 |
| Unknown-usage requests | 3 | 4 |
| Known reported input / output tokens only | 34,647 / 55,832 | 10,281 / 24,734 |
| Reported reasoning tokens (known only) | 54,843 | 24,325 |
| Total measured native-clock wall | 779.387s | 779.428s |
| Actual dispatched input events (not native steps) | 12 | 650 |
| Actual dispatches while model request pending | 0 | 149 |
| Episodes with no input | 0 | 2 |
| First input, mean among action episodes | 54.017s (4/4) | 80.724s (2/4) |
| Model request median / p95 (timeouts included) | 35.326s / 64.000s | 74.745s / 100.022s |

Actual provider prices unavailable. Seven formal model requests did not return token usage. Known-token totals and request count are **not** complete actual cost, do not justify a dollar savings percentage or equal-quality cost reduction. The continuing condition had a maximum two model requests per title versus five direct, and direct is limited to one input per valid ticket. For multi-input tasks, e.g. 15 hits or 10 landings, the direct input ceiling alone can preclude completion; it is **not** a fair unrestricted quality baseline. Same screenshot observations, visible rules, typed guards, max effort and per-call completion cap were retained. No aggregate wall-time win, and first input was slower/absent in the continuing arm.

## What the failures actually taught us

1. Formal Mole persistent twice returned well-formed but invalid typed selectors containing unsupported `maxFill`. Strict interpretation correctly rejected both rather than silently dropping a constraint and widening authority. Original direct got three hits; continuing got zero. The prior 15-hit development pass is therefore not reliably reproduced. This is schema/compiler reliability, not just hardware speed.
2. Formal Table Tennis produced 473 real pointer dispatches under one long max proposal; peak3 and terminal reset0, not victory. Direct peak2 with five native steps, terminal reset0. More inputs are not equivalent to task success.
3. Held-out Marble Maze persistent both requests timed out (100.03s, 78.82s, usage unknown) with no initial action; direct three safe arrow pulses after lengthy reasoning, 0/4 openings. Transfer to spatial control fails.
4. Held-out Control Tower demonstrates useful concurrent feedback from real visible observations and native consequences. It also exposes limited high-level semantic coverage and excessive latency: first contract selected uniquely matching blue planes only; second plan never returned. Near-pass peak regressed as native misses accumulated.
5. Under native continuous clocks, expensive full thinking is legitimate only if a reusable low/mid layer can act safely before and between sparse higher decisions. This adapter's measured visual path has no such independent semantic VLA yet. Future compare equal-duration action chunks in all arms, shared VLA, same total budget, and genuinely new tasks; [next concrete test](NEXT.md).

## Reproduction and integrity

Original [Skydive Game Bench 2.0](https://github.com/waple0820/skydive-game-bench/releases/tag/v2.0), copyright 2026 Wang Feng, MIT. Exact upstream tag object and commit pinned; SHA-256 of distribution in [upstream.json](../docs/skydive/upstream.json), MIT notice retained. Native official benchmark is all 65 uninterrupted games under its rules; individual practice is not scored for leaderboard, no submissions made. All inputs were ordinary isolated local browser pointer/keyboard events from actual screen pixels, explicitly visible native rules and own real actions. No game DOM, hidden variables, game implementation, RNG seed, injected game clock or scorer as policy input. Random practice instances not seed-matched; development-domain repeat and held-out games disclosed. One correct synthetic vision probe only demonstrates the actual authorized input path interprets image content, not backend architecture.

- Exact setup and optional isolated model reproduction: [README](README.md). `python -m skydive_lab.prepare` verified original pinned bytes again after all runs.
- `python -m skydive_lab.test_guard`: 36 malformed contract cases, 14 adverse transport checks, ticket behavior tests; all passed. `python -m skydive_lab.verify_evidence`: all 11 recorded development/formal episodes, all captured result/frame hashes, total **28 actual model requests including probe and development**, 748 recorded scoped input dispatches, and independent audit evidence hashes verified. No model/paid API required for verification.
- Public `docs/skydive/evidence`: exact sanitized model reply/usage and timing/action trace gzip (all runs including failures), actual request frames and feature rows, periodic actual observed frames, native terminal captures, independent visible audit and contact sheets. The audit keeps original relative proof paths; deduplicated all-mask sheets, reaction pairs and Control Tower transitions are additionally copied to evidence/audit, raw WebM hashes are in manifest. All original full silent videos are retained locally; the development uncut MP4 and formal labeled continuous excerpt are public.
- No API credential, route, private source identifiers, private user screens, upstream implementation, model weights, or game audio published. No paid cloud/GPU provider initiated, no third-party leaderboard submission. Evidence for these isolated noncompetitive visual practice tasks does not establish arbitrary desktop safety.

Development result: `Mole Patrol` actual native 55.0s pass, 15/15, 44 accumulated misses, 41.746s full max request. [Entire 63.76s uncut actual recording](../docs/skydive/video/mole-development-uncut.mp4). Independent visible reaction median 280ms (all 15 audited, 240–320ms, 40ms video quantization); separate receipt→input mean34.05ms. Initial Mole failure and Table partial progress retained. None of that is added to the formal 0/4 denominators.
