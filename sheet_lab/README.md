# Lab 011 · A strong planner plus a real spreadsheet

A correct global plan was valuable in Lab 010, but exact image transformation did not need an LLM, and the tested local 8B frequently consumed its entire shared completion budget before returning JSON. This experiment moves the high-level work to a genuinely semantic problem: interpret a natural-language request, determine what to calculate or refuse, and leave verified arithmetic and actual UI interaction to a fast local layer.

**Real environment.** [Jspreadsheet CE 4.15.0](https://github.com/jspreadsheet/ce), a third-party spreadsheet editor component, with separately installed official integrity-pinned MIT assets and [jSuites 5.6.5](https://github.com/jsuites/jsuites). An isolated loopback browser loads only original fictional 8-row sheets. Both planner modes consume the same exact user instruction and the same table reconstructed from captured pixels. The model cannot type, click, read internal sheet data or calculate with hidden state. The local adapter translates a validated bounded semantic contract into real source-cell arithmetic formula strings and uses ordinary visible input in H2/H3. It checks actual displayed numeric values by CPU OCR, and verifies the source A:G and all other result cells remain unchanged. No production user spreadsheet or external website is touched. This is a calibrated narrow skill, not arbitrary spreadsheet editing or OS-wide automation.

[Protocol](PROTOCOL.md) · [upstream environment and pinned assets](../docs/sheet/upstream.json) · [independent task hashes](../docs/sheet/author/manifest.json) · [frozen formal study](study-registration.json).

## Why reserve a final answer?

The original local Qwen3-8B Q6_K native-thinking experiment shared all 4,096 output tokens with the final typed answer. For Lab 011, the verified local llama.cpp b13741 runtime uses its supported `--reasoning-budget 4096`, with a further **1,024 output tokens reserved for the final answer plus 16 boundary tokens** (actual maximum 5,136). This preserves the full prescribed thinking budget rather than trying to make a neural planner faster by truncating its thought to a short answer. Authoritative total counts come from the real server; the channel breakdown is diagnostic retokenization of its actual returned strings with the same model tokenizer.

Four new independently authored gate tasks, frozen before inference at commit `89ae933`. All four completed normally with a JSON payload, but only **3/4** passed the literal allowed schema and **2/4** represented the correct intent and computed value. Actual output count **4,343**, input **2,219**, model-request wall **80.496s**, whole gate **98.972s** including local model initialization. One answer used the prohibited empty conjunction `[[]]` rather than explicit all-rows `[]`; a second invented a specific rule for an ambiguous request. Neither was repaired or rescored. All four naturally ended before the 4,096 thinking boundary, so this does not itself test the forced-budget-exhaustion path. The reserved channel changes the admission protocol, but does not prove semantic intelligence. [Gate registration](gate-registration.json) · [all local outputs](../docs/sheet/local-gate-raw.json).

A separately authorized optional compatible planner, **deepseek-v4.1-flash-1214 max**, was next tested on **four separately authored fresh tasks**, not the prior failed prompts (freeze before actual inference at `9fa8b35`):

| Measure | New high-level gate |
|---|---:|
| Complete typed and exact intent/value | 4/4 |
| Actual input tokens | 2,387 |
| Actual output tokens incl thinking | 1,547 |
| Server-reported reasoning tokens | 1,333 |
| Request wall sum | 14.441s |
| Complete gate wall | 14.445s |

The minimal separately measured protocol probe produced real valid JSON with 48 input / 37 completion / 31 reported reasoning tokens at 1.490s. [Probe](../docs/sheet/api-probe.json) · [new high-level gate registration](api-gate-registration.json) · [complete actual gate outcomes](../docs/sheet/api-gate-raw.json). Both gates used independent inputs, so the results are **not a model head-to-head ranking**. The API model requested max effort with generous total completion ceiling 16,384; the service returned normal stop and reported actual reasoning usage. The exact underlying backend enforcement of a separate thinking reserve is not independently established. The local protocol has a distinct configured reserve; do not conflate it with the API backend. No raw provider routing metadata, endpoint, credentials or lexical thought traces appear in the evidence. Actual API monetary cost is unknown; the measured token counts and walls are not a bill. No Modal instance or other cloud GPU was launched.

## Fast, verifiable actual interaction

Five independent actual vocabulary screenshots cover the entire declared, visible cell-text alphabet: each allowed ID, Group, integer Units/Price, Status, Region, Channel. Pixel templates read exact observed ink shapes and hold if unknown; no generator answer, hidden table state or task labels. This is a highly scoped font/layout adapter, not a generic OCR result. In a development measurement on one actual sheet, full-table CPU RapidOCR recognized 56/56 strings in 9,705ms, whereas the calibrated exact glyph lookup of the same table shape took about 3ms. Actual result numerals still use CPU OCR. The former OCR measurement came from the earlier development probe, not a formal test-wide latency claim.

The six development instructions were independently created. Reference plans executed successfully on **6/6** tasks including the expected protected-source rejection; the conservative fast grammar achieved **3/6** and explicitly abstained on unknown complex requests without input. All actual calculated values came from the upstream formula engine. Two complete development runs are preserved, before and after tightening the formula allowlist and static asset verification. Early calibration held on a single changing focus-corner pixel and encountered a Chrome-denied ephemeral port; adjusted anchor bounds and safe high loopback port selection before any frozen formal trial. [First dev raw](../docs/sheet/dev-first.json) · [final dev raw](../docs/sheet/dev-final.json) · [actual calibration screenshots](../docs/sheet/calibration). After formal evaluation, the public-label reproduction command was also executed independently: [12 real dev replay attempts](../docs/sheet/dev-public-reproduction.json), again reference 6/6 and fast 3/6, no model calls.

**35 negative admission checks** rejected malformed goals, source writes, formulas outside the finite arithmetic allowlist, unauthorized target cells, invalid filters, stale/revoked/stopped and expired actions, already-populated output cells, and disallowed keys. Zero actual UI events originated from these rejected attempts; positive legal control emitted three actual actions and a correct visible value. [Full fault logs](../docs/sheet/faults.json). This is a constrained implementation test, not a security proof for general external websites.

## Frozen actual same-guard comparison

On the six independent formal goals each strategy has an identical source RGB capture, actual user prompt, same grammar and typed contract guard. Mode order rotates by case. Fast-only abstains on uncovered goals. Always-high actually calls the chosen max-effort model for **every** goal, while retaining fully covered deterministic grammar as the authoritative exact interpretation on known phrases. Selective-high uses the same grammar and same high-level model when needed, but avoids invoking the high model on entirely covered requests. This is a routing comparison; it does not claim the high model is asked to solve simple arithmetic or that always/selected model calls share cached responses. A second high model response is a separate actual request on the same input. See [the complete frozen protocol](PROTOCOL.md). No formal labels were read by the policy; the grader reads them only after all attempted and unrun rows are recorded.

**Formal result: fast 0/6, always high 5/6, selective high 5/6.** Both high strategies got all five executable tasks right through actual formula entry; both missed the required clarification on the sixth. All 12 admitted actual formula writes were verified, zero inappropriate input across 18 trials. Both called the model six times; no selective-call or cost advantage in this holdout. [Full results and clocks, complete failure records](RESULTS.md).

[![Actual real editor evidence](../docs/sheet/card.png)](RESULTS.md)

## Reproduce the actual local application and results

Python 3.13.7, actual Google Chrome 159.0.8154.113 with Playwright 1.59.0, device scale 1, en-US, fixed 1200×720 viewport. The pixel template reader holds on unmatched visible layout/font; do not disable it for an unfamiliar version. Source packages are pinned and SHA-512-verified; exact served asset SHA-256 recorded. No upstream JS packages or model weights are redistributed, and no npm install/lifecycle script runs.

~~~powershell
# From FoveaFinch root, a fresh project environment:
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install playwright==1.59.0 rapidocr==3.10.1 onnxruntime==1.31.1 opencv-python-headless==5.1.0.95 numpy==2.3.5 Pillow==12.2.0
.\.venv\Scripts\python.exe -m sheet_lab.fetch_upstream
# Independent developer reference and fast paths; no API/model:
.\.venv\Scripts\python.exe -m sheet_lab.development --run reproduction01
.\.venv\Scripts\python.exe -m sheet_lab.faults --run reproduction01
# Optional local model protocol gate: fetch verified official GGUF first.
.\.venv\Scripts\python.exe -m compiler_lab.fetch_larger
.\.venv\Scripts\python.exe -m sheet_lab.gate --run reproduction01
~~~

For the optional stronger planner, independently arrange your own explicitly authorized compatible local endpoint/model/credentials. The source contains no service route or credential and never transmits a real user's files. The interactive configuration accepts credentials without echo, or recognizes process-local configuration variables. Authorized model calls may incur costs on your service; no hourly or token price is promised. Use the exact registered public model/effort to compare the published result and check your own account limits first.

~~~powershell
.\.venv\Scripts\python.exe -m sheet_lab.api_session
# privately configure loopback base/model ID/key, then public model label
# session sends a minimal actual probe and stops if unsuccessful.
# commands while private session is running:
# gate reproduction01
# study reproduction01
# quit
~~~

Each run uses a new alphanumeric output label; prior evidence is never overwritten. The session retains the credential only in memory and excludes routing information/secret from result files. Model requests send only synthetic table rows and user goals. A different model, version, quantization or API backend is a new condition, not a replication of the same numerical model result.
