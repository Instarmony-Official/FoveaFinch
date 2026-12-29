# Lab 012 · versioned workflow contracts in a real spreadsheet

[**Complete measured research result**](RESULTS.md) · [Formal preregistration](PROTOCOL.md) · [author workload allocation](DESIGN.md).

Same real third-party Jspreadsheet CE and actual `deepseek-v4.1-flash-1214 max` high-level planner, direct next-output versus global contract. Both 9/9 strict actual workflow success, global 42.1% fewer model requests and 23.9% lower task wall. Actual local updates finish during a real pending high reply in dynamic tasks; the shared local loop supports both policies. See [actual uncut recordings](../docs/sheetflow/video/), formal input, label, result and screenshot logs. This is a bounded mixed workflow experiment, not proof of general desktop control or actual service prices.

## Run locally

The one-click offline research preview at repository root displays actual archived videos and metrics. It launches no model or API. To reproduce actual coverage:

~~~powershell
# One-time from repository root, Python 3.13 / installed Chrome:
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install playwright==1.59.0 rapidocr==3.10.1 onnxruntime==1.31.1 opencv-python-headless==5.1.0.95 numpy==2.3.5 Pillow==12.2.0
.\.venv\Scripts\python.exe -m sheet_lab.fetch_upstream
# Read actual published screenshots and scores without model calls.
.\.venv\Scripts\python.exe -m sheetflow_lab.verify_evidence
# Run the actual editor on three dev tasks with clearly labeled known-reference
# transport; the scripted wait tests executor concurrency, NOT model inference.
.\.venv\Scripts\python.exe -m sheetflow_lab.development --run reproduction01
.\.venv\Scripts\python.exe -m sheetflow_lab.faults --run reproduction01
~~~

Optional real high-level experiment requires your own authorized compatible **loopback** interface and exact registered standard model. The private command accepts route, endpoint, credential without echo and keeps credentials in memory, or uses your process-local configuration variables. Actual external inference can cost money; check your own limits. No credentials or specific source configuration embedded. No paid provider/resource auto-purchase or cloud GPU is triggered.

~~~powershell
.\.venv\Scripts\python.exe -m sheetflow_lab.api_session
# after private configuration and exact-model read-only identification:
# study reproduction01
# quit
~~~

Runs use a fresh alphanumeric label; never overwrite evidence. The actual study is bounded to 34 new high-model requests at most, fixed independently authored nine pairs and fast reference, full original max reasoning. The renderer uses a fixed local browser viewport and narrow glyph domain; reports unknown layout/pixel boundary hold rather than recovering with hidden sheet data. Actual measurements are machine/service-dependent. Upstream dependencies separately installed and verified by Lab011 [pinned manifest](../docs/sheet/upstream.json).
