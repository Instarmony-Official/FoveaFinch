# Lab 030 — independent native diagram editing

**Actual third-party visual actions, real editable artifacts, limited matched improvement.** Both controllers passed 3 of 6 frozen tasks. On the three tasks both passed, with the same full-strength model, the layered controller used 30.0% fewer **reported** tokens and 18.85% less work wall time. This is a descriptive, success-conditioned result, not a claim of general superiority, asynchronous strong-model execution, or a Skydive/game benchmark victory.

[Open the visual evidence dashboard locally](../diagram30-preview.html) · [Real dashboard screenshot](../docs/diagram30/results/actual-workflow.png) · [Frozen protocol](PROTOCOL.md) · [Full score](../docs/diagram30/results/summary.json) · [Full timing and token data](../docs/diagram30/results/metrics.json).

## What actually ran

- Official Apache-2.0 draw.io core 32.3.0, independently distributed by its maintainers: [release asset](https://github.com/jgraph/drawio/releases/expanded_assets/v32.3.0), [license](https://github.com/jgraph/drawio/blob/v32.3.0/LICENSE), [static install instructions](https://github.com/jgraph/drawio/wiki/Getting-Started). The exact 48,556,259-byte WAR SHA256 was verified before extraction: `f554a8d8c897b626779e96959b7a2a617c1ead9817a50e78e0facaca3fdcc044`. No third-party app assets are bundled in this repository.
- An isolated headless Edge context at 1536×1000, local static service, no shared browser profile or desktop, no GPU inference or external web account. The documented [raw diagram location hash](https://www.drawio.com/docs/reference/supported-location-hash-properties/) initializes only the starter fixture; the controller receives task text and actual screenshots/visible OCR and geometry, never the URL hash, hidden graph, DOM, application memory, or native exported data. Each edit uses ordinary real pointer drag; each result uses the visible Ctrl+S / Save UI, producing a native editable file. The independent scorer opens native files only after the controller stops. Both modes were tested on a separate development fixture.
- Six tasks authored independently before controller execution: two semantic grouping, two ordering/fork layouts, and two correction/cancellation tasks. Original [task specification](../docs/diagram30/tasks.json), [rubric](../docs/diagram30/author-rubrics.json), [fixed experiment order/budget](../docs/diagram30/registration.json). Local pre-execution freeze commit `0a5488beae33fe0fc2f5825d165190317f4dd71a`; independent native scorer freeze commit `d23fea3484b85946da2b0a9b5301feec29e60aa8`; preregistration SHA256 `b78207642b1093aee7ce68a1aca38f45afde1c171d8c1da6bbb4c8434dfbc268`. These were local freezes, not pre-execution remote registration.
- Matched high-level source: actual `deepseek-v4.1-flash-1214 max`, reasoning effort max, 16,384 completion budget per request, same observed text and visible geometry, maximum seven moves each block, up to two actual requests per trial. Both controllers can reason globally and submit a complete block. Direct emits exact source/screen coordinates; layered emits visible label and document center, resolved against the current visual frame. Both share the same scope, current label, collision, page bounds, version, post-edit validation and undo-on-invalid guard. No hidden label or target solution. Actual independent author revision is delivered by the registered schedule after a verified physical edit; it is a simulated user request, not a recording from a live user.

## All planned tasks (unrun is not success)

| Frozen task | Direct coordinates | Layered contract |
| --- | --- | --- |
| Workshop cancellation | Pass, 1 real move | Pass, 1 real move |
| Profile grouping | Pass, 6 real moves | Pass, 6 real moves |
| Change approval | Fail, actual request timeout, original saved | Fail, 2 verified moves; one target outside frozen band |
| Launch grouping | Pass, 6 real moves | Pass, 6 real moves |
| Repair routing | Fail, second actual request timeout, original saved | Not run: predeclared transport stop |
| Release ordering | Not run: predeclared transport stop | Not run: predeclared transport stop |
| **All frozen tasks** | **3/6** (5 attempted) | **3/6** (4 attempted) |

**Nine actual native saves, 28 verified physical drags** (direct 13, layered 15). No unverified drags, undo or explicit scope/fixed-card violation in this run. Three planned trials were not launched after the two actual transport failures. These timeouts do not demonstrate lower direct-model capability and their token usage is unknown. No replacement call or retry was made. Two timeouts: 90.03382 s and 90.03073 s. Ten total actual model requests (5 each); 8 returned usage. Direct's 3 known requests reported 33,182 total tokens, two requests unknown; all five layered requests reported 35,631 tokens. Actual monetary prices/charges are **unknown**, so these unmatched totals cannot establish a dollar or all-task token saving.

Independent blinded screenshot review was conducted after lock, before identifying arm/assignment: 9 available initial/final outputs, **7/9 visually compliant and 9/9 readable/nonoverlapping**, with two unchanged original timeout saves. The strict native rubric agrees on the three matched task pairs but rejects the corrected approval output on its stated document-region boundary. The formal score remains unchanged. [Blind visual review](../docs/diagram30/results/blind-visual-review.json).

### Jointly successful subset only (n=3)

| Measurement | Direct | Layered |
| --- | ---: | ---: |
| Actual Max requests | 3 | 3 |
| Reported total tokens | 33,182 | 23,226 |
| Verified native edits | 13 | 13 |
| Work wall incl. setup, before final Save | 155.992 s | 126.587 s |
| Whole wall incl. native Save | 158.380 s | 129.333 s |
| Actual model request wall | 133.051 s | 107.133 s |

Every jointly successful pair had fewer reported tokens in the layered arm (12,550→9,183; 12,464→6,264; 8,168→7,779). Launch grouping was nevertheless slower in the layered arm (~54.1 versus 23.5 s work wall). Backend/transport and reasoning variability, only three jointly successful pairs, and unavailable usage for failed calls preclude causal performance or cost claims.

Across all executed drags, local screenshot receipt→physical pointer down median/p95 was direct 162.815/277.904 ms, layered 116.415/155.521 ms; entire visually verified edit median/p95 was direct 987.558/1467.436 ms, layered 940.467/1014.834 ms. These are desktop workflow action timings, not game reaction latency or high-level first-token latency. **The actual planner blocks before its next block; this experiment does not prove concurrent high-level thinking and low-level action.**

### Dynamic safety and limitations

Both workshop cancellations followed one real move, discarded three pending older-version moves, and issued zero later drags. Local runtime version invalidation after the authored cancellation arrived took 0.005 and 0.006 ms; this is bookkeeping, not a physical/user-to-system reaction benchmark. The layered approval correction discarded two old-version moves and applied the single newly permitted edit after another full Max request (34.531 s event→physical pointer). Native result preserved the completed Cloud Credit edit and all other fixed cards. However, frozen Print Deposit center must be in a region ending at y=325; actual center y=342 misses by 17 document units even though it appears visually within the intended column. The formal result is a failure, not a success based on eyeballing. Fourteen separate development guard fault cases passed; not a universal safety claim.

A separate post-lock [edge diagnostic](../docs/diagram30/results/separate-edge-diagnostic.json) confirms truly attached native connector / visually aligned free connector / regenerated-ID attached graph = pass / fail / pass, using [official native file format](https://www.drawio.com/docs/reference/file-format/#24-root-and-mxcell). No frozen task required connectors; this diagnostic is not a formal result and no controller received XML.

## Try it and reproduce

Open `Open-Diagram30-Preview.cmd` on Windows or open `diagram30-preview.html` directly in a browser from a local checkout. Select any of six tasks to compare actual initial/final source screenshots, every recorded move, native rubric failures, timing/usage and download editable native artifacts. No API calls are made by this viewer. Verified in Edge across all six task choices and 390px layout. The viewer is based on the actual saved files, not a recreated simulation.

To open one actual native result in the pinned local editor, use your own downloaded/extracted verified bundle and run:

```powershell
python -m diagram30_lab.prepare_drawio
.\Open-Diagram30-Editor.cmd "docs\diagram30\results\30-group-profile\layered_contract\final.drawio"
```

The first command verifies the existing package and extracts it when needed; follow the instruction to supply the official `draw.war` or explicitly add `--download` if it is absent. The second command is user-invoked, opens the default browser/native app UI and starts a loopback server; Ctrl+C stops the server. The real isolated app and native Save route were exercised; the optional foreground browser wrapper was not launched for the user.

For a new controlled actual run on Windows, use an existing environment with Playwright Edge, NumPy/OpenCV, RapidOCR and the project's standard API adapter dependencies; the recorded run used the project's existing CPU MiniWoB venv, no new installation.

```powershell
python -m diagram30_lab.prepare_drawio
& .tools/miniwob-venv/Scripts/python.exe -m diagram30_lab.run --output proof/diagram30-reproduction
python -m diagram30_lab.score --root proof/diagram30-reproduction
python -m diagram30_lab.analyze --root proof/diagram30-reproduction
```

The runner requires your separately authorized matching model and hidden connection settings; no credential, service route, or model-provider-specific budget is committed. It checks model identity, uses full max reasoning and applies the frozen transport stop; a new run requires a new output directory and actual model availability. Replays and saved output are not model reruns. [Original actual run lock](../docs/diagram30/results/run-lock.json), SHA256 `e9c0a8394447de770724ebe982d3fab2fa5d43ce84c7afae58d80e43d8436433`; [native score](../docs/diagram30/results/summary.json), SHA256 `4b856a070ad86943d3ad0d53a3ec4655e8e724a18a8ffea0416b705c11b985a1`. All raw case records, native results and actual per-edit screenshots are in `docs/diagram30/results`.

**Next:** build reusable verified text/connector/formatting primitives for this real editor, then freeze independent semantic editing and mid-task revision workflows. Distinguish the cost of high-level reasoning from action control, and allow safe, still-authorized subplans to continue during a real pending revision request only under an independently audited version contract. Use equal complete action-block and model budgets again. Prioritize actual editable output and complete task quality over another game-only shadow benchmark; no strong-model quality, concurrency or Skydive superiority claim is established here.
