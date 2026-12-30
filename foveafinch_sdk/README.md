# FoveaFinch Live Diagram Studio — SDK 0.1 preview

A local, reusable, **pixel-only** visual editing SDK for a deliberately narrow native draw.io workflow. Review a typed global edit contract, authorize it, see the actual current editor screenshot and every pending ticket, change your goal, explicitly retain only unchanged actions, cancel, and download a real editable .drawio. User authority is separate from any model.

**The default is a useful offline fixture/manual workflow, not simulated AI.** No API, inference, model download, GPU or paid service is required for the default demo. An optional configured full-Max planner can propose contracts; only the user authorizes them. Real pending-request overlap was demonstrated in Lab031, while the new SDK's first actual opt-in service smoke received HTTP409 and safely stopped. [Complete SDK evidence and limitations](../docs/diagram32/RESULTS.md).

[Watch the actual 15.52-second offline user-panel recording](../docs/diagram32/evidence/recording/actual-offline-studio.mp4) · [Actual validated control panel screenshot](../docs/diagram32/evidence/revised/panel-final.png).

## Quickstart (tested on Windows)

**Already set up for the previous FoveaFinch diagram labs?** From the repository, double-click `Open-FoveaFinch-SDK.cmd`. It chooses the existing project Python environment if available. Or:

```powershell
& .tools/miniwob-venv/Scripts/python.exe -m foveafinch_sdk
```

**Clean checkout:** Python 3.13 on Windows, installed Microsoft Edge, CPU, and the verified official draw.io v32.3.0 static bundle. Install dependencies in an isolated venv, not the system Python:

```powershell
python -m venv .venv
& .venv/Scripts/python.exe -m pip install -r requirements-diagram-sdk.txt
& .venv/Scripts/python.exe -m diagram30_lab.prepare_drawio --download
& .venv/Scripts/python.exe -m foveafinch_sdk
```

Dependencies and pinned bundle require an initial legitimate network download if not already present; this SDK does not automatically download or install anything at runtime. The official Apache-2.0 draw.io WAR is 48,556,259 bytes, SHA256 `f554a8d8c897b626779e96959b7a2a617c1ead9817a50e78e0facaca3fdcc044` ([official pinned release](https://github.com/jgraph/drawio/releases/expanded_assets/v32.3.0), [license](https://github.com/jgraph/drawio/blob/v32.3.0/LICENSE)). To provide a previously verified package instead, save it as `.tools/diagram30/drawio-v32.3.0.war` and run the same preparation command without `--download`. No app assets or weights shipped in this repo.

The launcher opens one private loopback dashboard in your browser. The editable diagram runs independently in a fresh headless Edge context. Keep the terminal open. The dashboard link contains an ephemeral session capability in its fragment; **do not share the local link or expose the server**. Click **End local session** (save your native copy first) or Ctrl+C in the launcher to stop. All output defaults to ignored `proof/sdk-sessions/`, not your real diagram directories.

### Try the actual offline correction

1. Review the clearly labelled **fixture_supplied** initial proposal. Click **Authorize exact displayed proposal**. It creates three current-version tickets but does not edit yet.
2. **Step once**. The actual native Rights Review card is renamed Rights Check; two remaining tickets are visible.
3. **Load demo correction**. Read the new free-text goal and verify the one checked old ticket, Asset Intake → Rights Check. Click **Submit revision / new goal**. All old queued/checked tickets are revoked; only the explicitly checked one is reissued into v2. With **Run retained tickets during replanning** checked it actually executes while waiting for a new typed proposal. There is no AI or fake model request.
4. Review the prepared *remaining* typed JSON (Private Vault destination and exact red fill), click **Review typed draft**, then **Authorize exact displayed proposal** and **Run authorized**.
5. **Save native copy** via the actual visible editor, then **Download .drawio**. The independent native checker verifies exact directed attached arrows, labels, geometry and styles. Try a fresh session where you Step once and then **Cancel queued work**; you can still save the first approved rename without applying obsolete work.

The [fixture and independent checker](../docs/diagram32/demo/README.md) were authored separately. The local UI screenshot, export and native score in the evidence folder are actual, not a recreated mock. The free-text goal is a readable user scope; offline mode does **not** turn arbitrary natural language into actions. The JSON editor and stable-ticket checkboxes make that human authorization explicit.

### Your own trusted diagram / optional model

```powershell
python -m foveafinch_sdk --starter "C:\path\to\your-trusted-fixture.drawio"
```

Use a disposable single-page 900×550 local diagram with light-colored, distinct rectangular cards and readable short labels. Give a goal, submit revision/new goal, enter a typed draft, review, authorize, run/step. Your original starter is not overwritten; exports are separate files in the session output directory. Calibrated scope only; this is not general OS automation.

Model mode is **explicit opt-in**, sends actual current visible diagram text/geometry + your goal and verified operation history to your separately authorized **loopback** OpenAI-compatible endpoint. The product uses the same configured high-level model at requested `max` reasoning, 16,384 maximum completion, one pending HTTP request, bounded user-triggered request count; no automatic purchase, provider substitution or transport retry. Provider-internal inference timing and dollar cost are unknown. Define configuration only in the local process environment, never in source, an issue, or a tracked file. Example with masked local input (PowerShell 7):

```powershell
$env:FOVEA_API_BASE = Read-Host "Authorized loopback API base"
$env:FOVEA_API_MODEL = Read-Host "Exact model identifier"
$env:FOVEA_API_KEY = Read-Host "Credential" -MaskInput
$env:FOVEA_PUBLIC_MODEL = Read-Host "Non-secret public display name"
& .venv/Scripts/python.exe -m foveafinch_sdk --model --max-model-calls 2
Remove-Item Env:FOVEA_API_KEY,Env:FOVEA_API_BASE,Env:FOVEA_API_MODEL,Env:FOVEA_PUBLIC_MODEL -ErrorAction SilentlyContinue
```

You must click **Ask configured model** (or explicitly request it after revision). The model result remains a proposal; you must review and authorize the exact displayed proposal before any new operation. Any explicitly retained old ticket may continue during a pending async request, with fresh pixel/lease validation, but a wrong-version or superseded response is discarded. If the configured service fails, no fallback or automatic retry. Cancel stops new mutation admission; it does not promise to abort an already pending external request or a previously admitted atomic UI gesture. Use only your own approved service and synthetic/trusted diagrams, because your explicitly requested visible content is sent to that service.

## Developer API

`DiagramSession` is the local controller; its one owned worker is the only browser input owner. The UI/CLI use the same public methods. The model worker (optional) has no browser object and never commits authority.

```python
import time
from pathlib import Path
from foveafinch_sdk import DiagramSession

def wait_until(session, predicate, seconds=20):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        state = session.snapshot()
        if predicate(state):
            return state
        time.sleep(.05)
    raise TimeoutError("session state not reached")

# New disposable directory. Default starter and plan are explicitly
# fixture supplied, with zero calls to any AI model.
with DiagramSession(Path("proof/my-sdk-demo")) as session:
    state = session.snapshot()
    tickets = session.authorize(state["proposal"]["id"], state["version"])
    session.run(step=True)
    state = wait_until(session, lambda s: s["verified"] == 1)
    # User explicitly preserves the precise stable operation at index one.
    goal = state["demo"]["revision"]["userRequest"]
    session.revise(goal, [tickets[1]], state["version"], run_retained=True)
    state = wait_until(session, lambda s: s["verified"] == 2)
    remaining = [
        {"op": "addEdge", "sourceLabel": "Rights Check", "targetLabel": "Private Vault"},
        {"op": "fill", "sourceLabel": "Private Vault", "color": "#F8CECC"},
    ]
    proposal = session.prepare(remaining, state["version"])
    session.authorize(proposal["id"], state["version"])
    session.run()
    wait_until(session, lambda s: s["verified"] == 4)
    session.export()
    wait_until(session, lambda s: s["latestExport"] is not None)
    native_artifact = session.latest_export_file()
    print("Editable native copy:", native_artifact)
```

| Method | Meaning |
| --- | --- |
| `DiagramSession(out, starter=None, goal=None, model_config=None, max_actions=24, lease_seconds=120)` | Own a fresh isolated session and fresh output directory. Constructor does not start browser. Context manager starts/waits/cleans; alternatively `start(); wait_ready(); close()`. |
| `snapshot()`, `screenshot()` | Current version, readable actual visible scene, queued/checking/admitted/verified status, proposal, actual timing/usage; PNG bytes or None. |
| `prepare(operations, version, origin='manual_supplied')` | Validate the exact bounded grammar and create a reviewable proposal, without authority. |
| `authorize(proposal_id, version)` | The user's explicit authorization for this exact current proposal; creates at most 8 leases, no action until Run/Step. |
| `run(step=False)`, `pause()` | Run authorized queue or one macro; pause rejects not-yet-admitted work. |
| `revise(goal, retain_ids, version, run_retained=True, ask_model=False)` | Atomic new version; exact current pending IDs only, copied unchanged into new leases. Prior in-flight admitted macro permitted to finish/rollback. |
| `cancel()` | Revoke queued/checking work and stale requests; explicit new revision required to re-arm. |
| `request_model(version)` | Requires `ModelConfig.from_env()` opt-in, current goal/version, and no ambiguous active old plan. Returns no implicit authority. |
| `export()`, `latest_export_file()`, `close()` | Pause and request actual native Save/Save As, retrieve verified exact path, release owned browser/server and finish bounded pending request. |

Typed operations (one JSON array of 1–8 exact objects; no arbitrary shell, keystroke strings, DOM, paths or network operations):

```json
[
  {"op":"rename","sourceLabel":"Old Label","newLabel":"New Label"},
  {"op":"addEdge","sourceLabel":"New Label","targetLabel":"Target"},
  {"op":"removeEdge","sourceLabel":"Target","targetLabel":"Obsolete"},
  {"op":"fill","sourceLabel":"Target","color":"#F8CECC"},
  {"op":"bold","sourceLabel":"Target","bold":true},
  {"op":"move","sourceLabel":"Target","targetDocumentCenter":[450,250]}
]
```

Each macro reobserves current RGB right before input; the source/target labels must be unique, card geometry and allowed scope valid. New arrows require actual active green source point and blue target outline on ordinary drag. If a new crossing causes the ordinary connected-ink graph to become ambiguous, the SDK *only* accepts the additional strict actual selected source-X/target-ring/selected-stroke + additive-ink proof preserving prior visible ink, otherwise rolls back or holds. Deleting an unresolvable old/crossing arrow is still outside the supported safe scope. Native attachment IDs are **not** read by the controller; independent test scoring reads actual exported native documents only after control ends.

## Current boundary and tests

- Pure ledger and grammar: `python -m foveafinch_sdk.test_ledger`.
- Actual installed editor and complete CLI/panel revision, cancellation, native Save/Save As/download, responsive UI, local HTTP boundary and disconnected-panel verification: `python -m foveafinch_sdk.test_panel --output proof/sdk-panel-reproduction`.
- Actual developer API crossing, cancellation during already admitted macro, heartbeat loss: `python -m foveafinch_sdk.test_api --output proof/sdk-api-reproduction`.
- Independent pixel connector tests: `python docs/diagram32/connector-dev/check.py`.
- Explicitly **non-AI** local fixture HTTP transport test of async scheduling and stale reply refusal: `python -m foveafinch_sdk.test_transport --output proof/sdk-transport-reproduction`. This is not a real model, token/cost measurement, or default runtime option.
- Actual opt-in transport smoke (requires your independent API authorization, at most two actual requests; no repeat transport error): `python -m foveafinch_sdk.test_model_panel --output proof/sdk-real-model-reproduction`. It asks for hidden local config if environment absent; any failure is retained.
- [Complete measured results and known failures](../docs/diagram32/RESULTS.md).

The session has a bounded 24 physical mutation default / 64 maximum and 120s default authorization lease, one in-flight native atomic macro at a time. Physical macro admission is linearized under the version lock; the native gesture already admitted may complete or rollback safely if cancel/revision arrives mid-gesture, no *new* stale macro is admitted. The panel default 8s authenticated heartbeat revokes queued actions if the panel is disconnected; reconnect cannot silently re-arm it. API-only sessions have no browser-panel heartbeat unless configured.

Python optimization flags `-O` / `-OO` are refused because the shared native visual verifier uses assertions. This is a research preview on one official pinned editor/theme/viewport, not production security, general desktop intelligence, or game/Skydive superiority. Unsupported geometry, ambiguous text/edge, hidden/overlapping paths, unknown theme and unverifiable changes fail closed. If rollback cannot be visibly verified, halt the session and inspect manually. Do not use on untrusted live accounts or destructive systems. Real-diagram logs/visible observations stay in the explicitly selected local session output; do not publish private logs. Model route/keys remain in memory and are not bundled. [Security guidance](../SECURITY.md).
