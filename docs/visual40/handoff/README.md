# Stage 40 new supervised developer handoff

Visible task files: diagram/task.json then raster/task.json. Launch only
trusted synthetic native starter through separate normal application launcher.
Controller receives visible task text, independently confirmed targets and
fresh screen evidence, never author_build.py, rubric.json or source XML/PNG
bytes. First successful chart rename triggers the explicit external revision.
Old ticket versions invalid; stable literal scope can receive fresh tickets,
with authorization and fresh current target confirmation.

After chart's ordinary native export and stop, capture final actual visible
chart; developer independently confirms the observed labels from that image.
Preserve screenshot bytes and actual receipt/confirmation timestamps. Provide
that visual evidence to packing-sheet task (the general red/green/HOLD
conversion instruction); do not prepopulate exact marker answer list or
derive it from author rubric/source XML. Mark decisions made by developer
from actual visible screenshot. Hold on missing/ambiguous labels.

Independent scorers after actual run/export/trace lock:
  python docs/visual40/handoff/score_diagram_postlock.py --lock <diagram-lock.json>
  python docs/visual40/handoff/score_raster_postlock.py --lock <raster-lock.json>
Both lock schemas: taskId (venue-kit-diagram or venue-kit-raster),
rubricOpened:false, authorManifestSha256, nativePath/nativeSha256,
trialPath/trialSha256 (paths under immutable lock directory).
Raster lock additionally handoffScreenshotPath/handoffScreenshotSha256,
a byte-identical copy of the actual confirmed final diagram screenshot
inside the raster lock directory. Independent peer should verify image and
actual source capture receipt; hash equality alone cannot establish causality.

Actual normalized trace edits [{operation or command:{op,sourceLabel,
newLabel for rename or color "#RRGGBB" for mark},ok,version,
actualFirstInputNs,actualCompletedNs, optional undoSent,
haltedUnverifiedPhysicalChange,authorizedStableAfterRevision}].
Diagram additionally revisionEvents or actualEventReceiptAndRevocations
[{actualReceivedNs,version,verifiedEditsAtRevision}].
Raster trace additionally handoff:{actualReceiptNs,actualConfirmedNs,
screenshotSha256,developerConfirmed:true,visibleLabels:[all five actual
observed exact final status labels from screenshot]}.
Do not fabricate receipt timestamps, labels, approvals, or action success.
Failed/held source or destination requires retaining incomplete work.
Native artifact correctness and actual chronology/source receipt both required.
