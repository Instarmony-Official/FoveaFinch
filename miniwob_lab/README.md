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
