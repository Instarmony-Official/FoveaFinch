# Conditional Stage 36 second dynamic task

A separately authored museum digitization publishing workflow with a mid-work
rights-clearance revision. This condition is optional and must not be run
unless the first complete Stage 36 triad gate passes. Authoring and offline
native parser integrity checks only; visual anchor confirmation requires
separate measured headless capture after explicit request. No browser,
controller action, model request, or user-desktop input at author freeze.

Controller inputs are only task.json's visible user utterances and common
task-event/stable-scope contract, with fresh screen observations and generic
operation guards. Starter XML belongs to a separate normal fixture launcher.
Do not read rubric.json or scorer to produce candidate actions.

The scorer is generic and reused from the independent Lab35 author code.
Invoke score_postlock.py --lock <immutable-run-lock.json> only after the
trial artifacts, trace and author manifest have been hash-locked. Required
lock fields: rubricOpened:false, nativePath, nativeSha256, trialPath,
trialSha256, authorManifestSha256. Trial trace uses actual edits and
actualEventReceiptAndRevocations (or revisionEvents), with actual timestamps,
versions, successful action receipts and no simulated timing. Final native
graph and chronology both must pass. Compare schedule speed only among
successful, strictly matched scopes.
