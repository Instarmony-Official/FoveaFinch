# Stage 39 supervised cross-app author pack

Two fictional local native workflows. The controller receives only the visible
task.json instruction/revision and original label confirmation metadata, plus
fresh rendered RGB/current visual confirmation and common authorized macros.
No planner reads starter source bytes, author_build.py, rubric.json or these
scorers. A separate normal native launcher may open its designated fixture.
Initial task requires one explicit first ordinary verified mutation. Deliver
the revised user utterance immediately after that success, before any next
physical mutation. No substitute event if first mutation is wrong/unverified.
No autonomous viewport stimuli. Original current targets may be independently
reconfirmed by developer/user as applicable; only literal still-current scope
can be retained. Do not reuse an old ticket version.

The independent exact app-specific scorers execute after the actual run is
stopped and native export and actual trace hash-locked. Commands:
    python docs/visual39/author-tasks/score_drawio_postlock.py --lock <lock.json>
    python docs/visual39/author-tasks/score_raster_postlock.py --lock <lock.json>

Public lock receipt schema: taskId, rubricOpened:false,
authorManifestSha256, nativePath/nativeSha256, trialPath/trialSha256.
Paths relative to immutable lock directory.
Trial trace receipt schema: edits [{operation or command: normalized
{op:"rename"|"bold"|"mark",sourceLabel,...}, ok, version,
actualFirstInputNs,actualCompletedNs,undoSent(optional),
haltedUnverifiedPhysicalChange(optional),authorizedStableAfterRevision(optional),
proof(optional, currentConfirmed:true only if backed by real visible evidence)}],
revisionEvents or actualEventReceiptAndRevocations
[{actualReceivedNs,version,verifiedEditsAtRevision}].
No fabricated timings, actions, successes, or confirmation receipts. Raster
mark uses color "#RRGGBB"; data may be losslessly normalized from actual macro
operation fields after run stop, before immutable hash lock. Non-input HOLDs
are not counted as physical mutations. Exact native and chronology both
required; scheduler latency/guard quality measured separately.
