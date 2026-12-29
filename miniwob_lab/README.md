# Lab 007 · external MiniWoB++ v1.1 transfer

First independently authored third-party browser task environment. [Official v1.1 release](https://github.com/Farama-Foundation/miniwob-plusplus/releases/tag/v1.1), [pinned source](https://github.com/Farama-Foundation/miniwob-plusplus/tree/a7658beb68e1d3572329e06734c5822bd284ddc8), MIT license. The upstream checkout is local, clean, and **not distributed in FoveaFinch**. The user does not need to sign into a browser or website.

## Setup and reproducibility

This run uses Windows Python 3.13.7, Chrome 159.0.8154.113 and official compatible ChromeDriver 159.0.8154.112 (Google's [version-selection procedure](https://developer.chrome.com/docs/chromedriver/downloads/version-selection)). The benchmark driver and [RapidOCR 3.10.1](https://pypi.org/project/rapidocr/3.10.1/) wheel were downloaded over HTTPS with the official package/version, wheel SHA checked. OCR code/models under Apache-2.0 per [upstream](https://github.com/RapidAI/RapidOCR) and [model notices](https://github.com/RapidAI/RapidOCR/blob/main/python/MODEL_LICENSES.md); models remain local and are not bundled here. [Environment manifest](../docs/miniwob/environment.json).

Install into an isolated project environment, not global Python. On the measured Windows computer the dependencies/driver/source are kept under ignored `.tools/`. A previous attempt to install legacy rapidocr-onnxruntime 1.4.4 failed because it does not support Python 3.13; the modern package works. The venv inherits pre-existing system site packages; pip did not uninstall/modify their originals, and its warnings concern unrelated inherited packages.
~~~powershell
git clone --depth 1 --branch v1.1 --single-branch https://github.com/Farama-Foundation/miniwob-plusplus.git .tools/miniwob-v1.1
git -C .tools/miniwob-v1.1 rev-parse HEAD
python -m venv --system-site-packages .tools/miniwob-venv
& .tools/miniwob-venv/Scripts/python.exe -m pip install .tools/miniwob-v1.1 rapidocr==3.10.1 selenium==4.55.0 gymnasium==1.4.0
# Get the official ChromeDriver matching your installed Chrome build:
# https://googlechromelabs.github.io/chrome-for-testing/latest-patch-versions-per-build-with-downloads.json
# Place its extracted executable at .tools/miniwob-deps/chromedriver-win64/chromedriver.exe
& .tools/miniwob-venv/Scripts/python.exe -m miniwob_lab.smoke
& .tools/miniwob-venv/Scripts/python.exe -m miniwob_lab.development
~~~
For different machines, adapt only legitimate browser path/compatible driver and record versions. Inference is local/offline, not actual account automation. Each browser starts a disposable headless profile, navigates only the official local file:// task, uses a process-specific closed loopback proxy, host resolver rules and disabled background network. The OS/network/browser global settings are unchanged.

## Actual adaptation smoke (development only)

The official task RGB is 160×210, task timer defaults to 10 seconds. Three published task families were inspected ONLY on predeclared development seeds 101/202 before formal seed resets; checkbox uses train split in dev and test split in formal. The permitted input is utterance + copied RGB. The wrapped upstream observation is never exposed in full; the custom extractor returns no fields, and no DOM/ref/answer state is read by the agent. Clicks, keys, text and scroll use official coordinate primitive actions. OCR detects visible text; generic computer vision detects squares, buttons, edit fields, slider geometry and selected state. Same resolver/fresh-pixel checks for the two model modes. The handwritten dev-ticket helper is not imported by the formal runner.

The real development suite, with separately labelled 300-second timer configuration and human-specified tickets, yielded **6/7 full raw reward** (basic click 1/1, checkbox training 2/2, form/slider 2/2, autocomplete 1/2). The second autocomplete typed-text postcondition could not be verified from pixels, so it stopped rather than guessing. OCR on visible randomized strings confused e.g. lowercase l / uppercase I; the first resolver also missed selected colored squares and focus-shifted slider geometry. Those development failures are preserved, and the fixes were generic color/contour/containment/unique-confusable logic, not seed-answer branches. Final noncached OCR queries n=22, median 174.66ms, max 405.13ms (2 local CPU threads, no GPU OCR). Entire final development suite 25.03s including browser startups. Adapter source costs are approximately 278 lines official harness/boundary, 292 lines vision, 426 lines shared verifier/executor, 105 lines typed tickets, 21 lines prompts; these are real new integration efforts, not zero-cost transfer.

[Actual official smoke](../docs/miniwob/smoke.json) · [initial failed dev tests](../docs/miniwob/development-initial.json) · [second dev pass](../docs/miniwob/development-v2.json) · [final dev pass](../docs/miniwob/development-final.json). These are not model scores or held-out results.

[Fixed seeds](registration.json) · [protocol](PROTOCOL.md) · [adapter freeze, reward clarification](ADAPTER_FREEZE.md) · [method hashes](method-freeze.json). The official reward scales positive results by remaining time; record its original output and official raw reward (full correctness = raw 1) separately via a trusted environment reward callback. The optional 300s configuration is a timer-only **nonstandard condition**, never pooled with official scores.


## Formal held-out result: the deadline is the blocker

The frozen experiment completed on one local NVIDIA GeForce RTX 5070 Ti Laptop GPU (12 GB), using the official pinned Qwen3-8B GGUF Q6_K through llama.cpp, native thinking enabled (4,096 output tokens including thinking, 8,192 context, greedy). Both paths received exactly the task utterance, RGB-derived visible inventory, same bounded semantic input primitives and same fresh-pixel control verifier. Sparse asks for a finite sequence; direct asks for one semantic ticket at a time. All 48 preregistered rows, including unrun rows, are in the published data. Actual study wall time including load, browser setup, all inference and shutdown was **1,239.92 seconds**, within the 1,500s cap. The next complete pair required admission of at least 330s; the remaining ~260s could not admit it. All eight official checkbox-transfer rows and the first separately relaxed pair were attempted, 10/48 rows; 38 explicitly not run. Neither form-sequence nor use-autocomplete was reached in the formal study. The primary family has four novel official test-mode seeds. This is a bounded experiment on that family only, not a representative MiniWoB++ score.

### Original benchmark 10-second clock

| Four attempted seeds per mode | Sparse | Direct |
|--|--:|--:|
| Full raw reward | 0/4 | 0/4 |
| Mean official/default reward | -1 | -1 |
| Mean official raw reward | -1 | -1 |
| Model calls | 4 | 4 |
| Structurally valid first replies | 3/4 | 3/4 |
| Actual input tokens | 5,247 | 5,151 |
| Actual output tokens (with reasoning) | 9,594 | 13,751 |
| Aggregate model wall time | 228.22s | 331.43s |
| Aggregate active wall incl late replies | 248.00s | 353.14s |
| Actual ordinary input primitives | 0 | 0 |

All eight environments timed out before their complete model response. The harness counted full real model wait and token use, then polled terminal state without injecting a stale action. The experiment preserves the task's original official time-scaled reward, episode raw reward, and natural response wall time after its original 10-second deadline. Three structurally valid replies each arrived too late; the remaining one each exhausted its output budget. **Neither architecture can solve these official timed trials in this synchronous-first configuration.** A valid late contract is not task success.

### Separate nonstandard 300-second condition

The single attempted relaxed pair, first preselected seed 1153984859, shared the exact utterance and initial RGB SHA-256. Only the common timer changed, equally for both; official task logic and scoring function remained unmodified.

| One attempted pair | Sparse | Direct |
|--|--:|--:|
| Full raw reward | 1/1 | 0/1 |
| Official raw reward | +1 | -1 |
| Default time-scaled reward (not original clock) | +0.685127 | -1 |
| Model calls | 1 | 4 |
| Actual input tokens | 1,290 | 5,241 |
| Actual output tokens (with reasoning) | 2,341 | 14,966 |
| Model wall time | 65.80s | 346.81s |
| Task active wall incl late replies | 95.42s | 356.10s |
| Total wall incl browser setup | 106.12s | 365.51s |
| OCR wall time | 16.68s | 3.66s |
| Actual ordinary input primitives | 6 | 1 |

Sparse: the real 8B returned a sequence of five checks and Submit; the pixel verifier executed each, and the official evaluator confirmed raw +1. Direct: the same model chose one correct check, followed by three whole-budget length-limited responses, with the final reply arriving after the relaxed deadline. It did not inject a late click. No operator supplied a missing answer. The direct mode was allowed the same per-call native output budget, up to six calls, same per-episode limits, same vision and trusted verifier. Its 356.10s observed elapsed time includes reasoning that returned after the 300s task terminated.

The screenshot evidence shows the same actual start frame, five checked boxes immediately before successful Submit at 95.42s, and one checked box in the other run at 266.76s before timeout. These are captured **event snapshots with actual timestamps, not a continuous recording**. All start/final trial frames and the exemplar's complete event sequence are included. Terminal images can be black because the upstream task has ended; success is established by the official return, not an artist's reconstruction.

[Evidence card](../docs/miniwob/card.svg) · [actual screenshot contact sheet](../docs/miniwob/contact.png) · [sparse frame sequence/timestamps](../docs/miniwob/primary-frames/sparse/timeline.json) · [direct sequence/timestamps](../docs/miniwob/primary-frames/direct/timeline.json) · [complete raw experiment including 38 unrun rows, model prompts/responses/actions/clock](../docs/miniwob/formal-runs.json) · [all scored rows and paired aggregation](../docs/miniwob/scored.json).

![The same seed in the separately relaxed condition, captured real event frames](../docs/miniwob/contact.png)

### What was learned, what was not

This is a real end-to-end transfer of one finite skill onto an independently authored environment, under an explicitly **nonstandard** clock. It is a positive correctness demonstration and a negative official deadline result. It is not matched equal-quality evidence: no pair in either condition succeeded with both modes. Do not infer an equal-quality speed or cost advantage or claim to have beaten the benchmark, Skydive, or a generally intelligent CUA. No other formal-family results are available. The initial development pass actually had **six of seven** failures (one full raw success); the five failed binding/postcondition statement in the immutable preregistration addendum does not count every unsuccessful trial. The final human-ticket development pass was six of seven. Formal test outputs were not used to change the adapter, prompts or policy.

A second serious bottleneck appears after model inference: no-cache OCR wall was only 175ms median on the development machine conditions, but sparse's total real OCR work/wait during the measured formal relaxed episode was 16.68s. Local verified actions were separated by roughly 3–5 seconds, not millisecond reactions. This is a measured transfer-specific latency, not proof of a particular causal explanation; investigate screenshot/poll/recognition time and CPU/GPU interference separately. Reuse unchanged crop hashes rather than compromising fresh verification. No paid API was used.

### Recreate the published analysis; repeat the experiment

The raw data are enough to rerender the result card and contact sheet without loading a model or touching a browser task. These commands write a local reanalysis file rather than overwrite the published measurements.

~~~powershell
python -m miniwob_lab.score --input docs/miniwob/formal-runs.json --output proof/miniwob-rescore.json
python -m miniwob_lab.chart
python -m miniwob_lab.contact
# Before independently reproducing inference, install the pinned runtime/model
# as in compiler_lab and fielddesk. Reproductions should have their own outputs.
& .tools/miniwob-venv/Scripts/python.exe -m miniwob_lab.run
python -m miniwob_lab.score
~~~

The published seeds and outcomes are now known. A future development experiment must use development seeds for tuning and entirely new preregistered seeds/families for held-out claims.

## Research-preview conclusion and next falsifiable hypothesis

Labs 001–006 establish a working coordination pattern and same-quality sparse-call savings in finite skills tested in controlled environments; Lab 007 identifies where it fails to transfer under a real deadline. This is suitable as an early, reproducible research preview, not a production general-purpose agent or leaderboard claim.

A next experiment should preserve strong asynchronous reasoning and act sooner, not merely cut thinking or increase the timer. A fast generic local semantic candidate generator can propose only reversible, confidence-gated, visually verifiable primitives; both a direct fast-only policy and a parallel fast-plus-strong policy must use identical candidate generator, visual cache, action verifier and budgets. Versioned state captures, action leases and deadline cancellation prevent a slow contract from executing after a change. An independent task family with a reversible early action and a genuinely global constraint/change is needed: if no legal intent can be established, withhold the input. Measure original 10s task success, time-to-first-safe-action, postcondition and safety violations, actual model calls/tokens, replan and stale-response rejection. Use fresh seeds, preregister admission/stop rules, first instrument and test the common perception loop without any formal outcomes or new GPU training. If neither policy can safely meet the deadline, publish the failure, not a relaxed score. No external service, paid inference, or real account interaction is required.
