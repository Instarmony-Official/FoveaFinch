# FoveaFinch Visual Studio — supervised local SDK

**Current developer alpha:** [download compact pinned source ZIP](../docs/visual40/artifacts/FoveaFinch-Visual-Studio-Developer-Alpha-source.zip), [tested clean install / quickstart](../docs/visual40/ALPHA_QUICKSTART.md), [independent handoff and final export acceptance](../docs/visual40/RESULTS.md). The original Lab039 measured evidence remains below; the new developer release has separately documented limits.

**See the actual editor. Select what matters. Authorize exactly what may change. Revise without replaying obsolete work.**

A bounded visual editing SDK for two existing offline desktop-style applications, draw.io and JS Paint. Select a visible rectangle, label it, choose permitted operations, and confirm actual current pixels. Review, approve, step, run, pause, cancel, or revise a contract. The local worker validates current evidence and authorization before each bounded native mouse/keyboard macro, and exports a real editable diagram or PNG.

[Actual draw.io panel](../docs/visual39/initial-evidence/drawio-panel.png) · [Actual JS Paint panel](../docs/visual39/initial-evidence/jspaint-panel.png) · [Independent full trial results](../docs/visual39/RESULTS.md) · [Protocol](../docs/visual39/PROTOCOL.md)

**Manual/offline by default: zero model calls, not simulated AI.** Optional configured text-only Max advice is explicitly requested and reviewed. The person grants authority and confirms the visual target. These are isolated browser-based original editors, not arbitrary OS control. No Skydive victory or broad visual grounding claim.

## Quickstart (Windows)

Already set up with previous diagram and raster labs? Double-click Open-FoveaFinch-Visual.cmd, or:

~~~powershell
.\Open-FoveaFinch-Visual.cmd --app drawio
.\Open-FoveaFinch-Visual.cmd --app jspaint
~~~

The launcher chooses the existing project Python environment. Keep the terminal open. The local panel opens in your normal browser; all editing is performed in a separate owned headless editor, never other tabs/apps. The ephemeral loopback session capability is private: don't share that URL or expose it on the network.

**Clean checkout:** prefer the [tested compact Developer Alpha](../docs/visual40/ALPHA_QUICKSTART.md). It creates a fresh isolated Windows CPython 3.13 venv from exact pinned official archives, verifies both original editor releases, uses installed Edge/Chrome, and makes no high-level model/API request in default manual mode. Local CPU OCR is available via the pinned RapidOCR dependency. The prior Lab039 manual installation in the legacy full research repository is documented at the exact [original revision](https://github.com/Instarmony-Official/FoveaFinch/blob/c6adad03507a39a0358f39ba576c820a2ceac7ee/foveafinch_visual/README.md); avoid installing two overlapping OpenCV distributions in the fresh alpha.

### Try a real editing session

1. On the actual editor screenshot, drag a rectangle around a drawn card's colored interior (draw.io) or entire enclosed pure-white status interior (JS Paint). Use fine-adjust numeric edges if necessary.
2. Enter a unique target ID and exact visible label, select allowed capabilities, **Confirm target**. Confirmation compares the shown screenshot region to fresh native pixels.
3. Expand **Manual operations** and use the operation form or type the JSON below. **Prepare**, review the displayed proposal, then **Approve shown proposal**. The natural-language goal is readable scope, not automatically interpreted offline.
4. **Step** or **Run**. Current visual proof and authority are checked. If the rectangle is too small for a status fill, a visible HOLD prevents input. Re-select correctly and deliberately **Reconfirm existing ID**; old pending authority is invalidated. Unverified physical changes require a new session and human review.
5. Change the goal, uncheck superseded tickets and select only explicitly unchanged ones, then **Revise with selected retention**. Run retained work optionally while awaiting an advisory replan. Approve new proposals separately. Cancel stops new mutation admission; one already admitted atomic gesture can finish and verify.
6. **Export native** runs one ordinary verified native Save per session; **Download saved native** retrieves that same SHA-verified file without another Save. A current-view re-observation failure does not erase the saved bytes. A historically last verified screenshot is labelled as such and new input revoked; never treat it as a newly current frame. **End session** or Ctrl+C closes the isolated app. Artifacts/evidence remain in ignored proof/visual-sessions. Session logs may contain your own document labels and screenshots; review before sharing.

Manual draw.io example after confirming a visible card as card-1 with both capabilities:

~~~json
[{"op":"rename","target":"card-1","newLabel":"Safety Review"},
 {"op":"bold","target":"card-1","bold":true}]
~~~

JS Paint example after selecting the complete pure-white enclosed status square as status-1:

~~~json
[{"op":"mark","target":"status-1","color":"green"}]
~~~

Supply your own trusted disposable local starter; the original isn't overwritten:

~~~powershell
.\Open-FoveaFinch-Visual.cmd --app drawio --starter "C:\path\to\trusted-fixture.drawio"
.\Open-FoveaFinch-Visual.cmd --app jspaint --starter "C:\path\to\trusted-fixture.png"
~~~

The fixed original-editor profiles support readable short ASCII labels and enclosed status interiors. Arbitrary drawings, zoom/scroll/layout changes, tiny text or unrecognized controls may HOLD. Supported narrow macros: draw.io rename, set bold, move to separately confirmed visibly blank destination, guarded click/HOLD; JS Paint enclosed pure red/green fill, guarded click/HOLD. Drag requires the verified exact relocated current patch, so grid snapping or complex objects may fail and halt. No general keyboard/OS automation. Human grounding is essential.

## Optional real text Max planner

Use only a separately authorized loopback OpenAI-compatible provider. This sends the actual user goal, confirmed visible labels/boxes/scopes/digests, completed and retained operations, not raw images or hidden/native graph content. Actual max reasoning, 16,384 total generation cap, bounded call count, one pending request; new proposals need explicit approval. No automatic purchase, provider fallback or transport retry. Dollar cost and provider-internal inference time are unknown. Use only documents you explicitly permit the provider to process.

~~~powershell
# PowerShell 7, current process only; never save credentials in source.
$env:FOVEA_API_BASE = Read-Host "Authorized loopback API base"
$env:FOVEA_API_MODEL = Read-Host "Exact model identifier"
$env:FOVEA_API_KEY = Read-Host "Credential" -MaskInput
$env:FOVEA_PUBLIC_MODEL = Read-Host "Non-secret public model label"
& .venv/Scripts/python.exe -m foveafinch_visual --app drawio --model --max-model-calls 2
Remove-Item Env:FOVEA_API_KEY,Env:FOVEA_API_BASE,Env:FOVEA_API_MODEL,Env:FOVEA_PUBLIC_MODEL -ErrorAction SilentlyContinue
~~~

Ask Max is a real advisory request. Review exact proposal, approve and run. Revision can launch new advice while unchanged explicitly retained operations execute safely. A late previous-version reply never grants authority. If service fails, manual operation builder remains available; it cannot be mistaken for model output.

## Developer interface

The same VisualSession, Anchors, TicketLedger, Executor and Panel run both apps and the matched async variants. A single worker owns native browser input; an optional model worker sees only explicitly confirmed visible metadata. The loopback panel requires random session token, same origin, exact task version, bounded request schema and fresh target pixels. No app DOM or internal native state observed by policy. Bootstrap may load the explicit starter; after edits, ordinary native Save may collect the native copy.

~~~python
from pathlib import Path
import webbrowser
from foveafinch_visual import VisualSession, Panel

session = VisualSession(
    Path("proof/my-new-session"), "drawio",
    Path("docs/visual39/author-tasks/tool-library-handoff/starter.drawio"),
    "Developer-confirmed local edits only.",
)
panel = Panel(session).start()
session.start()
try:
    session.wait_ready()
    webbrowser.open(panel.url)  # privately on the developer's desktop
    # Real person reviews RGB and confirms targets.
    # snapshot(), confirm_target(...), prepare(ops, version, "manual_supplied"),
    # authorize(proposal_id, version), run(step=True), revise(...), cancel(),
    # export() and latest_export_file() expose the same reviewer-controlled flow.
    # Maintain the real panel heartbeat during use.
    input("Press Enter to close the owned editor.")
finally:
    panel.close()
~~~

A custom host must preserve explicit user confirmation of the displayed rectangle, allowed operation, current version and plan. Do not programmatically fabricate human authority or model advice. Disconnect revokes pending work. No network exposure or arbitrary OS control.

## Reproduce

~~~powershell
& .venv/Scripts/python.exe -m unittest foveafinch_visual.test_safety foveafinch_sdk.test_ledger -q
# Optional actual separately authorized model, bounded frozen test:
& .venv/Scripts/python.exe -m foveafinch_visual.formal39 proof/new-visual39-real
# Separate offline explicitly supplied example plans; no model score:
& .venv/Scripts/python.exe -m foveafinch_visual.formal39 proof/new-visual39-offline --offline
~~~

Independent tasks, shared user-assisted visual confirmation, actual logs and independent post-lock native score: [full results](../docs/visual39/RESULTS.md). Developer-agent proxy interaction timings are not measured human response times. Async variants have the same ready scheduler and available actions; provider latency variation is not evidence of hierarchical superiority.
