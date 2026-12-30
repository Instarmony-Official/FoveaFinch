# Lab 025 — asynchronous event verification is faster to consume; still fails timely new-instance admission

**No arm passed the joint offline admission, under either independent author.**
No native agent inputs, no new high-level API calls, no text generation, no
downloaded model, no changed native clock. This is not a Skydive task pass.
It is a directly measured counterexample to the idea that merely moving visual
verification off the foreground loop solves new-instance semantics. The
prior same-instance ROI06 result and the real spreadsheet v0.3 result remain
valid in their own bounded domains.

## 1. Frozen independent evidence

Original 28 independently captured native contexts from Mole Patrol, Fruit
Slicer, Table Tennis and Sky Hopper (all unmodified pinned local practice),
12 reference and 16 formal, 4,435 real packets, 3,790 distinct within-context
RGB observations, no capture overflow or failed ACK. Each formal window has
21 predeclared exact source action opportunities, 75ms spaced, not interpolated;
four external revocations use the real paced clock at offset975ms. The 16 formal
streams deliver 2,522 packets each arm, original active distinct rates
32.6–101.5Hz. Every packet is SHA-bound to the retained JPEG and decoded RGB,
with recorded source and receipt timestamp. Both independent authors examined
all 336 current checkpoints and reviewed actual lifecycle transition material.
They did not exhaustively semantically label every intermediate high-rate frame,
so very short events outside reviewed material may have been missed. This is
not an exhaustive native event census.

The disjoint-source audit found 775 exact decoded RGB hash values shared
between the original reference and complete formal streams despite distinct
contexts; one *reference-only* supplement predeclared eight new, later native
contexts and all 32 pairs (actual prior lag74.4491–89.6483ms), no change or retake
to the formal set. Exclude reference current **or prior** if its exact decoded
hash is in any formal packet. 33/80 reference rows excluded, remaining
47 (Mole12, Fruit11, Tennis13, Sky11), 4–5 disjoint reference contexts per
visible task. Same class or game sprite in different images is still related,
not a claim of unseen model training or game-agnostic zero-shot generalization.
Both independently frozen reference labels agree 848/858 candidate assignments;
10 disagreements excluded, not supplied as negatives. True class-specific
small heads are author-supervised diagnostics, not a simulated Max answer.
Original protocol, exact reference proposals and source all frozen before
inference. Both independent finite annotations and schema-scoring clarification
committed before first formal inference (local 2bf26906312cd3f85c43f398ec59b8b804081d13).
No formal labels read by the runner, only hash-locked; prediction lock made
before scoring both in separate passes. Original independently annotated
physical event boundaries and discrepancies preserved.

## 2. Implementation and actual comparison

A: old class-blind whole-frame proposals/eight crops, synchronous actual visual
tower. B: generic coarse RGB motion + at most four bounded local regions or
periodic global probe, synchronous same visual tower. C: same event trigger
and candidate caps, one real separate worker, no stale queued work, ROI06 fast
path consumes available source while semantic worker runs. All share exactly
same fitting data/threshold rule, candidate cap8, current per-instance complete
foreground certificate, original semantic TTL100ms, current action TTL100ms,
strict latest *actually delivered* source and goal version, and original
lease age; delayed result replays **actually consumed** consecutive RGB frames
before admission, not interpolated/stale previous output. Any visual break or
uncertainty closes an individual track. Scope ALL permits a separately
verified fresh clear instance (including visual reappearance with new lease);
ONE is first clearly visible instance, no replacement or automatic rebind.
Fixed formal checkpoints and same physical scope/clock/action cap every arm.
No per-title position/color/strategy in proposal or tracker; class heads
correspond to the four explicitly labeled visual contracts. All comparisons
are offline virtual pointer candidates, not a physical game action or click.

Actual BF16 local GameScaling-0.8B-S3 visual tower, official full weights
reverified SHA d553c0796833691e32277a937db649eaac39bae9a0028a63c964c12a261c2dfa,
revision f40c5875a145ac9682c9bbe0894fb7aa0394bd14. 153 actual visual tensors
191.87MiB, **zero text tensors**, actual RTX5070 Ti Laptop GPU, native Torch
SDPA/Transformers5.8.1/Torch2.10.0 CUDA13. No substitute mocked encoder.
Full weight verification1.392s, vision-only load1.435s, reference feature/fitting
4.391s. Model metadata, 6 explicit warmup calls, 121 actual reference feature
batches, 725 real formal visual forwards (852 overall including warmup and
reference). Peak actual allocated278.37MiB/reserved302MiB across formal jobs.
Actual GPU released after completion; no inference process left running.

## 3. Locked results from both independently scored annotation sets

Main results exactly agree under both independent labels, even though they
differ on some geometry and documented opportunities (30/33 vs31/33 events
with any predeclared eligible <=100ms checkpoint). Do not discard missing
opportunities. Both have 33 eligible documented full-clear event intervals and
277 positive all-required checkpoints; 27 natural no-authorized-target holds,
32 external-revoked checkpoints. All 48/48 paired runs complete, no worker
exception, source accounting exact, 39 synthetic fault/positive controls
passed. Each eligible event requires first correct current commit within100ms
of actual source delivery of onset. For simultaneous ALL targets, a checkpoint
only succeeds with **every** eligible instance, not picking one.

| Actual matched result | A full sync | B event sync | C event async |
|---|---:|---:|---:|
| First valid event within100ms /33 | **0** | **3** | **0** |
| All-required current checkpoints /277 |9|90|60|
| Complete task windows /16 |0|0|0|
| ALL events /25 |0|1|0|
| ALL complete checkpoints /136 |0|5|0|
| ONE events /8 |0|2|0|
| ONE complete checkpoints /141 |9|85|60|
| Actual virtual candidates (all independently judged valid) |9|95|60|
| Natural HOLD /27 |27|27|27|
| External revoke HOLD /32 |32|32|32|
| Wrong, retired/rebound/revoke/stale virtual commits |0|0|0|
| Actual dispatched source packets consumed /2522 |900 (35.69%)|1932 (76.61%)|2377 (94.25%)|
| Dropped actual source packets |1622|590|145|
| Minimum per-window distinct consumption Hz |8.58|23.36|32.58|
| Actual distinct consumption median per-window Hz |24.742|65.506|88.087|
| Active measured frames (not blanket HOLDs) |63|816|507|
| Actual active receipt→fast p50/p95 (ms) |4.827 / 5.557|5.016 / 12.379|4.925 / **6.275**|
| Actual active receipt→fast max (ms) |7.092|49.654|**200.927**|
| Actual all receipt→full processing p95 (ms)|96.790|47.003|17.477|
| True admitted distinct leases |6|12|7|
| Actual vision calls / candidate crops |268 /2144|234 /1180|223 /1134|
| Actual proposal extraction p95 (ms) |57.020|14.687|16.862|
| Actual vision crop batch p95 (ms)|34.287|33.812|37.971|
| Actual GPU forward only p95 (ms)|24.246|23.470|26.499|
| Actual worker p95 (ms)|93.034|50.409|57.153|
| Actual source receipt→job result p95 (ms)|145.545|59.031|65.920|
| Worker source→start p95 (ms)|55.984|16.606|19.863|
| Active fast processing overlapped with real semantic verification |0|0|**0**|
| Native agent actions / high-level API calls / text tokens |0/0/0|0/0/0|0/0/0|

A's low active p95 is based on only63 active samples; it lost most real
source packets and obtained just9 valid later candidates. C's p95 is an actual
active ROI metric, **not** time from event appearance to a correct decision;
one active worst-case >100ms (200.927) exists, was not used for an expired
dispatch; no real-time hard bound claimed. C's7 admitted ONE trajectories
produced60 correct later checkpoints, with first valid commit ages157.56–
762.58ms, median315.519ms; all too late for the 100ms initial event gate.
B's10 eventually recognized documented events yielded only3 within100ms.
A's2 eventually recognized events were540.76 and986.78ms. C consumed
more frames and reduced actual receipt→fast latency vs B but performed worse
on the task-level correctness objective. C did not create any ALL-class lease,
so there was no *active* ROI execution during an actual visual verification
span. Empty/pending fast-loop activity does not prove useful two-channel
simultaneity. No monetary cost or Skydive leaderboard comparison.

## 4. Decisive bottleneck, not a threshold-tuning invitation

The fixed negative-OOF +.015 reference calibration accepted legitimate
reference candidate counts: Mole **0/24**, Fruit **2/63**, Sky40/44,
Tennis9/10. All 848 consensus training assignments and class-context folds
are retained, no change to threshold after seeing results. The Moles/Fruit
classes and proposals are insufficient for new event recognition; event
execution scheduling cannot repair their semantic evidence. For C at
independently annotated source checkpoints only: primary author60 raw
legitimate candidates,23 correct raw class activations and3 wrong raw class
activations; second61,24,2, respectively. These are raw candidate-level
diagnostics (not all jobs had a labeled source and no safety claim about
unlabeled raw proposals). Correct class activation is not permission to
commit. C held 864 candidate-level class denials; 49 jobs and204 recorded
candidate dispositions expired from original semantic observation age despite
all current receipt→result p95<100ms; delayed source history, actual latest
packet, complete geometry and version still matter. No stale semantic verdict
was promoted by extending TTL. Revoke and natural HOLD were correct in both
independent scores.

**Stop this family of incremental tuning.** Stages 16–17 found both action
models too slow and semantically unsuitable; 23 established fast safe
same-instance continuation when a legitimate initial point exists; 23b–25
separately identify new-instance semantic recognition/proposal-to-fresh-lease
as the remaining hurdle. More ROI tracker tuning, broader candidate caps,
higher/fixed class thresholds, or a slower/bigger action generator is not the
next experiment. If the objective remains fully general real-time game CUA,
first require independent, high-recall open-vocabulary **current** object
discovery/localization (segmentation or detector that produces fresh per-instance
extent and explicit forbidden/ambiguous evidence) at realistic input service
time. Freeze new nonoverlapping title/sprite families and hard negatives,
screen-only, measure proposal oracle and semantic accuracy before coupling to
the proven ROI executor; do not select a new model/download until its official
license, compute footprint and genuine independent quality evidence justify it.
Alternatively ship/validate the actual v0.3 workflow benefit in user-facing
dynamic desktop work where the high-level contract remains stable enough to
exploit the known fast layer. This lab supplies no valid live-game admission,
so no actual key/mouse step, Max call or extra compute follows.

## 5. Reproduction and evidence

- [Frozen protocol](PROTOCOL_EVENT01.md); [primary manifest](../docs/anchor/event-vision01-manifest.json);
  [supplement manifest](../docs/anchor/event-vision01-supplement-manifest.json);
  [locked reference proposals](../docs/anchor/event-vision01-reference-proposals.json).
- [Primary independent formal labels](../docs/anchor/event-vision01-heldout-primary-labels.json),
  [second independent formal labels](../docs/anchor/event-vision01/secondary-heldout-labels.json).
- [Complete genuine paced predictions](../docs/anchor/event-vision01-results/predictions.json) SHA256
  7af20374fba69ccc2af2fc19b2776d9124de298d35e502846232408f641c1f1b.
- [Two independent scores, every failure and raw timing](../docs/anchor/event-vision01-results/summary.json) SHA256
  ff80319bce6804a400c73c27f27af624bc2a5d1ef7f8bd9394ad32132c5f15e2.
- [Post-lock real overlap, peak GPU and worst active deadline diagnostic](../docs/anchor/event-vision01-results/diagnostic.json).
- Verified actual offline Edge entry point across all336 checkpoints × both author scores × three arms; responsive 390px mobile, no network. [Actual viewer screenshot](../docs/anchor/event-vision01-results/viewer-example.png).
- Open [Windows local viewer](../Open-Event-Preview01.cmd) or [event-preview01.html](../event-preview01.html). The three arms show the exact same actual RGB at each of336 checkpoints, recorded virtual overlays, job timing and the independently selectable author score. It is a static offline evidence viewer, **not an interactive controller**.

Reproduce with the prior pinned official GameScaling-0.8B weights already
verified at the project-local ignored model cache, and existing native
Python/OpenCV/scikit-learn/CUDA PyTorch/Transformers. Output destination must not
already exist; this is a benchmark rerun, not a new independent heldout test.

```powershell
python -m anchor_lab.test_event01
python -m anchor_lab.run_event01 --reference docs/anchor/event-vision01-reference-primary-labels-v2.json docs/anchor/event-vision01/secondary-reference-labels.json docs/anchor/event-vision01-supplement-primary-labels.json docs/anchor/event-vision01-supplement-labels-review.json --heldout docs/anchor/event-vision01-heldout-primary-labels.json docs/anchor/event-vision01/secondary-heldout-labels.json --output proof/anchor-lab/event25-reproduction.json
python -m anchor_lab.score_event01 --predictions proof/anchor-lab/event25-reproduction.json --heldout docs/anchor/event-vision01-heldout-primary-labels.json docs/anchor/event-vision01/secondary-heldout-labels.json --output proof/anchor-lab/event25-reproduction-score.json
python -m anchor_lab.test_event_preview01
```

Native compositor-source capture is available in the two capture scripts using
the previously pinned offline practice environment; those immutable exact
source directories are retained, do not rerun in place or treat new native
captures as the same heldout test. Existing repository licensing and upstream
benchmark/model attribution unchanged. No external service, user credentials,
model weights or private account metadata in these artifacts.
