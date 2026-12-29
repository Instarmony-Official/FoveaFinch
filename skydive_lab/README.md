# Lab 013 — independent real-time visual control

This is FoveaFinch's first real game-crossing experiment on the original [Skydive Game Bench 2.0](https://github.com/waple0820/skydive-game-bench/releases/tag/v2.0) (MIT, published 2026-12-28), not the earlier purpose-built demo. The exact official commit, artifact hashes, and original license are in [upstream metadata](../docs/skydive/upstream.json). Use the native individual **practice** UI with original clocks. Individual practice is not leaderboard scoring and this is not the complete continuous 65-game test. No game implementation, hidden state, internal scoring hooks, DOM, gameplay JS or game-specific solver was read or used by either planner.

## A verified development pass, not yet evidence of general ability

[![Original native Mole Patrol pass, 15/15, Time 55.0s, Steps 15, Misses 44](../docs/skydive/mole-development-passed.png)](../docs/skydive/video/mole-development-uncut.mp4)

[Watch the entire **63.76s uncut normal-speed silent recording**, including navigation, countdown and actual waiting](../docs/skydive/video/mole-development-uncut.mp4). The published MP4 is an uncut re-encoding of Playwright's original silent 1280x900 25fps WebM, not simulated footage. The native game clock showed Passed at 55.0s, 15/15, native 15 steps and 44 misses. Model max reasoning request took 41.75s (3,129 input, 5,831 output, 5,737 reported reasoning tokens); original game continued in that time. Wait was not omitted. Then one genuine typed visual ticket clicked 15 actual targets; no misses were added during those 15 hits. Independent frame audit across all 15 visible hits: median appearance→visible hit effect 280ms (240–320ms, approximately ±40ms per video frame). The controller's different measurement was mean screen-frame **receipt→ordinary input completion** 34.05ms (95th percentile 41.88ms, max42.05ms). It is not a 34ms full perception/reaction or high-level reasoning claim. Two additional dispatches occurred during the terminal animation, not counted by native gameplay; formal revision detects visible native terminal card and revokes input immediately.

Development was explicitly gated. The first Mole Patrol trial ran the original clock for 60s and achieved 0/15: an otherwise valid max model response only arrived at 69.15s, correctly received no action. Original Table Tennis got 1:0 player/computer (not a five-point win), 69 native steps, 5 misses at 60s, after one true 8.28s max model response. The registered Mole retry above achieved a native pass, but this is one developmental result. It is not a guarantee of repeatability or a benchmark win.

## What this adapter actually does

1. Original native browser UI: isolated headless Edge via Playwright, network limited to the pinned local upstream file directory, audio muted. Navigation uses ordinary pointer wheel/click. No personal browser profile or OS-wide input.
2. Compositor screen stream: only `Page.startScreencast` / frame acknowledgements / stop, not page DOM, Runtime, accessibility, or game state. Fallback takes a new actual JPEG if no compositor frame arrives. Separate capture calibration (16+16+30 captures): PNG 235.2ms, JPEG 49.2ms, compositor 23.4ms capture wait, 22.4ms mean frame gap.
3. Generic HSV connected components with size/area/fill/region, motion tracks and fresh pixel selection. A common typed action/ticket vocabulary for visible target click, pointer-follow, key pulses, directional and drag actions, line-crossing events. The high planner sees actual screen images, visible original rules, generic component measurements and recent actual actions. No game-specific code, hidden answer, or trajectory in the visual executor.
4. Guard rejects unsupported types/fields, stale frame, out-of-arena positions, disallowed keys, focus/close/crash or expired ticket; release on stop. It cannot prove semantic correctness for arbitrary games: wrong model visual selectors may still produce safe but ineffective game inputs. The environment is isolated and disposable. A true model timeout and rejection are recorded, not silently repaired.
5. Full max thinking is real and not shortened to fake low latency. A request may run concurrently with the continuing grounded controller, but an initial valid ticket is needed before this first-generation controller can act. A visually trained low/mid-level action model is a distinct next-stage problem.

## Reproduce on Windows

Requires Python 3.11 or later, Git, Microsoft Edge (headless isolated channel), and the pinned packages in requirements.txt. In repo root:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r skydive_lab\requirements.txt
.venv\Scripts\python -m skydive_lab.prepare --fetch
.venv\Scripts\python -m skydive_lab.test_guard
.venv\Scripts\python -m skydive_lab.calibrate
.venv\Scripts\python -m skydive_lab.screen_bench
.venv\Scripts\python -m skydive_lab.verify_evidence
```

The explicit fetch obtains the pinned public MIT upstream distribution; never checks out or imports a game's internal rules/solver. No model call, credential, or paid service is required for these offline checks. Playwright may need its video recording encoder for optional raw live capture; if absent, install the supported FFmpeg package with `python -m playwright install ffmpeg` (requires a network download). Actual lab used an already installed Edge and encoder.

Optional reproduction with your own separately authorized exact `deepseek-v4.1-flash-1214 max` compatible API configuration:

```powershell
.venv\Scripts\python -m skydive_lab.api_session
```

The process asks privately for URL, exact model ID and credential (alternatively process-local environment variables); never paste them into a repository or log. A `probe NAME` makes one real visual request; `study NAME` runs the four registered native pairs. These make real model requests and may incur provider charges; use appropriate authorization and a hard spend/request limit. No actual API price was available in this experiment. Native randomization is intentionally not controlled via hidden state. New runs are not exact seeded reproductions.

[Development registration](DESIGN.md) · [Formal registration](FORMAL.md) · [Public captured evidence manifest](../docs/skydive/evidence/manifest.json) · [Original upstream MIT license](../docs/skydive/UPSTREAM-LICENSE.txt). [The completed four-pair independent visual audit and results](RESULTS.md) are now available: **0/4 vs 0/4 native passes**, but held-out Control Tower continuing feedback reached peak9/10 and final5/10 with 149 actual ordinary drag dispatches and eight visible native Landed increases during a second pending max-model request. Direct peak2/10/final0. See the [offline evidence preview](../skydive-preview.html), [22-second explicitly labeled continuous example](../docs/skydive/video/control-tower-pending-excerpt.mp4), and [next VLA admission test](NEXT.md). No unrestricted quality or cost win.
