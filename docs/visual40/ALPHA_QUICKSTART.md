# FoveaFinch Visual Studio — Developer Alpha

**See actual pixels. Choose and approve what may change. Correct the goal without replaying revoked work.** A compact local source package for real supervised editing in original draw.io and JS Paint, not an autonomous OS agent. No high-level planner/API request is made by default. The local CPU OCR verifier uses the bundled OCR assets of the installed RapidOCR dependency.

- Project: https://github.com/Instarmony-Official/FoveaFinch
- Earlier genuine text-Max cross-app evidence: https://github.com/Instarmony-Official/FoveaFinch/blob/c6adad03507a39a0358f39ba576c820a2ceac7ee/docs/visual39/RESULTS.md
- License: Apache-2.0. See LICENSE, NOTICE, SECURITY.md. Editor and dependency licenses remain with their upstream authors; see docs/visual40/ALPHA_THIRD_PARTY.md and the original editor licenses.
- This compact source ZIP contains the local Visual Studio runtime, two default disposable examples, a new cross-app handoff example, and exact setup locks; not the entire research repository, earlier SDK, app bundles, model weights or credentials.

## 1. Prerequisites and clean install

Windows x64; installed **64-bit CPython 3.13** (tested 3.13.7), Edge for draw.io and Chrome for JS Paint. Python and browsers are prerequisites and will **not** be installed or updated by this tool. CPU only; local OCR may run; no high-level model API, GPU, paid service, previous FoveaFinch checkout or developer cache required.

Extract this source ZIP into a **fresh writable folder**. Do not install over an existing FoveaFinch environment. The one-time setup downloads approximately 226.4 MB of pinned official dependency and editor archives, verifies SHA-256 before using them, extracts safely, and creates an isolated Python virtual environment. Keep roughly 1 GB local free space. All installation files stay in this folder; no global package or system settings changes. Default setup performs only the listed explicit official HTTPS downloads; afterward the offline editor requires no external service.

Double-click Setup-FoveaFinch-Visual.cmd, or use PowerShell:

~~~powershell
.\Setup-FoveaFinch-Visual.cmd
~~~

Wait for **Ready**. If setup stops, inspect its local .visual-install/installation-receipt.json and the message. It never silently retries, switches package sources, installs globally or deletes an existing environment. The draw.io release is Apache-2.0 v32.3.0 and JS Paint is MIT v1.1.0. The exact package hashes and official URLs are in docs/visual40/release-lock. The two known ancillary JS Paint symlink entries are skipped rather than created. The pinned pure-Python ANTLR runtime is the sole source distribution; the installer builds it locally with pinned setuptools and wheel and no online build dependencies. The installed OpenCV is the headless version, not two conflicting cv2 distributions.

Verify a completed install **without network**:

~~~powershell
.\Setup-FoveaFinch-Visual.cmd --verify
~~~

A developer who already explicitly acquired every exact pinned artifact can do a fresh disconnected setup using the matching original filenames:

~~~powershell
.\Setup-FoveaFinch-Visual.cmd --package-dir "D:\path\to\verified-archives" --offline
~~~

## 2. Open Visual Studio

~~~powershell
.\Open-FoveaFinch-Visual.cmd --app drawio
.\Open-FoveaFinch-Visual.cmd --app jspaint
~~~

One command = one owned local editor session. A private dashboard opens in your default browser. The native editor actually runs in a fresh separate headless browser context; it does not touch unrelated tabs or your normal desktop. Keep the terminal open. Do not share the local panel URL, which contains an ephemeral capability. End session closes the owned app. Ctrl+C is an emergency stop. The documented --no-open option suppresses auto-opening your browser and prints the **private** local panel link for use in your own browser or isolated test browser. Never share that link in an issue or report.

Default examples are synthetic disposable originals. Use your own *trusted local copy* only if you deliberately approve it:

~~~powershell
.\Open-FoveaFinch-Visual.cmd --app drawio --starter "C:\path\to\your-copy.drawio"
.\Open-FoveaFinch-Visual.cmd --app jspaint --starter "C:\path\to\your-copy.png"
~~~

Native original stays unchanged; one native Save export per session creates a separate real file. Logs and screenshots under ignored proof/visual-sessions may contain your actual document labels or images. Do not share them without review.

### How to edit safely

1. **Select:** on the left actual native screenshot, drag a rectangle around the colored interior of a readable diagram card or complete enclosed pure-white rectangle inside a status square. Use the visible Left/Top/Right/Bottom fields and Fine-adjust drawn rectangle if one-pixel precision is needed. For a raster status square, use the exact visible **item name alone** as its label (for example Stand, not Stand STATUS); the selected rectangle itself identifies the status square. Give it a unique simple ID, choose allowed capabilities, Confirm target. No native input occurs until you separately approve a plan.
2. **Review:** expand Manual operations. Use the operation builder or enter a typed JSON array. Example after confirming my-card with rename and bold:

~~~json
[{"op":"rename","target":"my-card","newLabel":"Safety Review"},
 {"op":"bold","target":"my-card","bold":true}]
~~~

For a confirmed entire blank status square with mark allowed:

~~~json
[{"op":"mark","target":"my-status","color":"green"}]
~~~

3. **Approve / run:** Prepare, explicitly review and Approve shown proposal. Step once or Run. The native worker checks exact fresh relevant target pixels, supported visual controls, authorized action/version and then actual ordinary mouse/key effects. A HOLD or unverified physical change means review current evidence. A target after an identity or pixel mismatch requires explicit current reconfirmation, not silent automatic rebind.
4. **Revise:** change natural-language goal, check only still-authorized pending tickets, select Run retained authorized work after revision if appropriate, click Revise with selected retention. Old version is revoked and selected stable work reticketed. New operations get their own separately reviewed/approved proposal. Cancel revokes all not-yet-admitted work. An already admitted atomic multi-input gesture may complete and verify; it cannot be interrupted at arbitrary individual keystrokes.
5. **Handoff:** after the verified last operation, use Export native for the ordinary native Save. A verified saved filename, byte count and SHA-256 appear. If the automatic browser download is missed, click **Download saved native**: this validates and downloads the same bytes, never executes Save again. Download current frame saves the actual displayed native screenshot PNG. If the native view cannot be re-observed after a successful Save, the button explicitly says **Download last verified frame**; this is historical last verified evidence, not a currently reobserved view. Pending work is revoked and new input requires another session. Use that verified final screenshot for the handoff only if you confirm it depicts the final reviewed chart; HOLD if unsure. No DOM or hidden native data is sent between apps.
6. End session. Create another fresh session for new work or if an unverified physical mutation halted the old one.

**Offline manual mode does not convert natural language into a plan.** The free-text instruction communicates scope; you supply or approve actual typed operations. Supported operations are deliberately narrow: draw.io visible rename, set bold, guarded click/drag to explicitly selected blank region and HOLD; JS Paint exact enclosed red/green fill, guarded click and HOLD. The fixed original UI profiles reject unclear geometry and unverified effects. No arbitrary OS input, general document reasoning, autonomous visual grounding, or claims of human time savings.

## 3. Try an actual cross-app handoff

The bundle contains **newly authored synthetic originals** and visible goals, not a precomputed raster answer list. You are the developer who makes the visual decisions. Read docs/visual40/handoff/diagram/task.json and launch with its starter:

~~~powershell
.\Open-FoveaFinch-Visual.cmd --app drawio --starter "docs\visual40\handoff\diagram\starter.drawio"
~~~

Confirm the actual visible item cards and prepare the initial scope. Step once as instructed. After the first verified action, use the separate revision text from that visible task file. Retain only unchanged pending operations, revoke the changed one and separately prepare the new work. Verify visible result, Export native and confirm the browser download or Download saved native. Review the **actual final native screenshot** (if only last verified frame is available, explicitly note that it is not a fresh post-Save view).

Then read docs/visual40/handoff/raster/task.json and open its distinct packing-sheet starter:

~~~powershell
.\Open-FoveaFinch-Visual.cmd --app jspaint --starter "docs\visual40\handoff\raster\starter.png"
~~~

Use only the observed final chart screenshot to interpret each actual named packing-sheet item's current status and the task's general READY/REPAIR/HOLD color rule. Confirm only the appropriate enclosed white status interiors, using exact item-name labels without a STATUS suffix; apply exactly the approved red/green operations, leave HOLD white, export native PNG and verify the actual downloaded bytes. Do not use the prior obsolete plan as handoff evidence. If the actual visual chart is unclear, stop instead of guessing. Both native outputs remain editable/usable outside this research environment.

## 4. Optional bring-your-own text Max provider

Explicit opt-in only. The local model-free path works without one. For trusted files whose visible labels and user goal you authorize sharing with your separately configured loopback OpenAI-compatible provider, in PowerShell 7:

~~~powershell
$env:FOVEA_API_BASE = Read-Host "Authorized loopback API base"
$env:FOVEA_API_MODEL = Read-Host "Exact provider model identifier"
$env:FOVEA_API_KEY = Read-Host "Credential" -MaskInput
$env:FOVEA_PUBLIC_MODEL = Read-Host "Non-secret public display label"
.\Open-FoveaFinch-Visual.cmd --app drawio --model --max-model-calls 2
Remove-Item Env:FOVEA_API_KEY,Env:FOVEA_API_BASE,Env:FOVEA_API_MODEL,Env:FOVEA_PUBLIC_MODEL -ErrorAction SilentlyContinue
~~~

Never put credentials in source, issue, URL, or saved logs. Ask Max explicitly. Actual configured text-only advisory request with user's confirmed visible labels, scopes, boxes and proof digests; **no screenshot images or native document hidden state** in the model input. It may run at max requested reasoning with limited calls. You always review and authorize exact output; no provider fallback, automatic purchase or retry. You can permit already authorized unchanged work to continue during actual pending advice. Service cost and internal model thinking duration depend on provider, not measured by this installer.

## 5. Developer integration and tests

Use the same public local session/controller API:

~~~python
from pathlib import Path
from foveafinch_visual import VisualSession, Panel
session = VisualSession(Path("proof/new-session"), "drawio",
                        Path("docs/visual40/handoff/diagram/starter.drawio"),
                        "Developer-confirmed edits only.")
panel = Panel(session).start()
session.start()
try:
    session.wait_ready()
    # Open panel.url privately in the developer's browser. Use same actual
    # visual confirmation and authorization, never fabricate human permission.
    import webbrowser
    webbrowser.open(panel.url)
    input("Enter to close the isolated editor.")
finally:
    panel.close()
~~~

Same methods used by panel: snapshot, confirm_target(current displayed frame/rectangle/label/capabilities/current version), prepare, authorize, run, revise, cancel, export, latest_export_file. The model worker cannot admit input. Same-origin local bearer capability for panel requests. Maintain real UI heartbeat to preserve live session; disconnect revokes queued work. No arbitrary external clients, public API server or app DOM.

Run the offline synthetic guard/ledger tests after setup:

~~~powershell
.\.venv\Scripts\python.exe -m unittest foveafinch_visual.test_safety foveafinch_visual.test_export foveafinch_sdk.test_ledger foveafinch_sdk.test_model_config -q
~~~

The source ZIP verifies its own source manifest at setup; pinned archives and installed dependency versions are verified again with --verify. Full-repository research evidence and source bundle construction are documented at the project site. This is a developer alpha, not finished commercial software. Its independent native outcomes, actual delay, scoped safety and known limitations are published transparently.
