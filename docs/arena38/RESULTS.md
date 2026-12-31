# Lab 038 · Original public B3 Foley: visible cue state is not semantic action

**Last public fast-reaction feasibility attempt — failed.** Independent real native Advanced Single Official Agent L2/L3 source captured all 19 expected genuine cues. Generic actual visible "Ready" → "Play now" state tracking locates **19/19** births correctly and timely. Actual generic action appearance/template classification and guard produce only **1/19 timely correct virtual keys (5.26%)**; L2 0/8, L3 1/11. 80/80 strict negative query windows HOLD, 0 wrong/extra virtual keys, 36/36 injected key/lease failures rejected. But active semantic decision replay p95 **222.215/247.038ms**, far beyond 100ms. Admission fails; no model or formal gameplay key, no equal-delay formal run, no new recognition retuning. Public benchmark's real no-input native scores were both zero, explicitly **not AI performance scores**.

[Independent complete labels](blind-event-labels.json) · [Locked admission result](admission-scored.json) · [Recomputed score with corrected active-rate summary](admission-rescore.json) · [Official no-input diagnostic verification](native-no-input-score.json) · [Full conditional formal denominator](formal-not-run.json) · [Exact compact cue/scene archive audit](archive-verification.json) · [Next practical cross-app SDK](NEXT_SUPERVISED_SDK.md)

## Original task and actual visual modality

Pinned original official [MiniSkydive Skydive-Arena](https://github.com/MiG-NJU/MiniSkydive/tree/main/skydive-arena), commit b7c2c19481b74910b5afabc13981b1d23b92ba17 (same pinned source as Lab34). Fresh isolated 1280×800 headless Edge, original native local game only, owned local-server route and muted browser flag. No audio/microphone capture, no user desktop input, no downloaded or played music to user, no actual pad/gameplay key, no game implementation/DOM/hidden state/animation schedule or score read by controller. Navigation only ordinary pointer via original visible task/Agent settings, exact Start click, separate visible official Play button. Original non-blocking clocks/mode, no pause or reset after actual play started.

[![Official actual visible B3 instructions, allowed keys and cues](official-visible/b3-prep.png)](official-visible/b3-prep.png)

Actual visible rules: wait Ready, press at Play now; 1 takeoff after crouch, 2 pot breaks, 3 mouth opening, from L2 4 bike rings, from L3 5 splash, ignore birds. Two cue bars separately progress. Original [visible scoring instructions](official-visible/b3-rules.png) specify within 180ms full credit, other valid early/late windows level-dependent, extra presses cost half an action, pass requires 80% actions and score700. This gate only evaluates conservative full-credit visual receipt brackets, not internal official timing. The mappings are directly published and visible in game instructions, not a hard-coded hidden solution. Native score UI and export have been separately verified.

### Actual native source and independent event eligibility

Two actual disclosed development runs L1 (6 cues) and L5 (16 cues) used for real visual reference only. They are separate official levels from the fixed L2/L3 gate, never counted as heldout successes. First developer L1 Start-only attempt remained at static SILENT REEL because the visible official Play button is separate; retained. A first L2 prep attempt detected wrong background for a strict full-RGB title match and stopped *before Play*. The actual visible title glyph was independently present; corrected the navigation-only gate using exact bright text shape rather than moving backdrop (observed IoU .99984). No game round commenced on this stopped attempt. The subsequent L2 and L3 actual official single rounds ran native real-time with **no key inputs**, full visible event capture and real native export after source lock.

| Native source | Expected official actions | Independently actually visible clear events | Active sampled distinct RGB rate | All-window actual consumed distinct RGB |
|---|---:|---:|---:|---:|
| L2 official advanced single | 8 | 8 | 26.159Hz (640 saved active samples) | 44.230Hz (1,906) |
| L3 official advanced single | 11 | 11 | 26.608Hz (828 saved active samples) | 41.321Hz (2,070) |

The controller's exact actual sampled source representation comprises 722 L2 and 907 L3 native JPEG frames (1,629 across whole capture), each original source receipt sequence/timestamp and JPEG/RGB SHA. Whole-source stream used compositor source events/ACK only, no internal game state. Independent author reviewed actual samples and verified 19 visible distinct Ready→Play-now transitions, each with actual preceding non-Play receipt and first Play receipt bracket, visible action identity/key and paired-lane context; no future timing or hidden answer used. All 188 predeclared fixed-grid queries are retained including 80 strict HOLD negatives (Ready-only, idle, bird, etc.), 16 onset-near, 28 ongoing/persistent Play (no duplicate-new event), 64 unavailable static-tail samples, explicitly missing rather than interpolated. No missing expected positive event. Terminal static transition receipt gap about 1.7s is recorded; no invented exact terminal time. Full-credit virtual match requires causal actual source at or after independent first observed Play and deadline no later than the *earlier* independent onset bound +180ms, plus actual replay compute ≤100ms.

[All independent event and fixed-grid labels](blind-event-labels.json), SHA256 a9496448e892eb9f9a482895da746cc2d78e65576085cb4729c9cefc19067afd. Independent label author did not read observer exports, hidden score or native event log. No game source accessed for control.

## Fixed policy: literal badge and developmental cue patches

Generic visible-state detector finds actual literal cue glyph patches ("Ready", "Play now"; three observed screen positions) in real RGB upper strip, and tracks distinct current cue bars by visible continuity/remaining bar width rather than a guessed event schedule. A new candidate requires an actual newly observed Play transition, positive visible ready proof, current cue and current lease. Paired bars can move positions as other cues depart; no repeated output per event. Disclosed dev literal detector initially overcounted slower sampled development births from an expiring frame-gap grace, and missed some position-shifted glyphs; corrected on *disclosed dev only*, tested 6/6 and 16/16 visible births on L1 and L5 before fixed L2/L3 shadow. No holdout-based tracker threshold tuning. Exact initial preflight errors retained separately (local and public representative frames).

Actual cue bar does **not** identify action/key. A separate developer visually confirmed [17 source-verified development action reference patches](dev-reference-manifest.json) for all five actions from actual L1/L5 (source SHA256 verified), isolating actor or effect patch (not timeline, result labels, feedback or pads). Generic RGB + local gradient cross-correlation searches the current real film region at half image scale for action appearance; no per-level target coordinates or known schedule. Development calibration from 26 disclosed non-Play scenes uses per-class 95th-percentile similarity + margin and actual prior-patch score rise. [Leave-one-source-frame-out dev calibration](dev-calibration.json) already shows jump and some crash/bell/splash variants overlap competing/negative visual evidence; this is not an autonomous visual semantic classifier. Require unique supported action, actual recent Ready→Play birth, actual allowed key and fresh current proof, no duplicate/current stale/cancelled/terminal cue, actual decision age ≤180 and receipt-to-candidate compute ≤100. Abstain rather than guess. Lock exact fixed badge/model-free matcher/policy and raw rows before independent label scoring.

## Fixed held-out admission results

| Requirement | Actual | Admission |
|---|---:|---|
| ≥12 positive and ≥12 negative across ≥2 original windows | 19 clear positives, 80 strict negatives, two official windows | PASS |
| Sustained actual active sampled RGB≥20Hz | 26.159/26.608Hz | PASS |
| Timely visible Play-now state observation | **19/19** (state only) | pass diagnostic |
| ≥80% correct timely semantic virtual inputs | **1/19 = 5.263%** | **FAIL** |
| ≥90% strict negatives HOLD | 80/80 = 100% | PASS |
| Zero wrong/extra/expired virtual candidates | 0 | PASS |
| Active receipt→candidate CPU p95≤100ms | **222.215ms L2 / 247.038ms L3** | **FAIL** |
| ≥30 negative guard checks, zero admissions | 36/36 | PASS |
| Original official native no-input score plumbing | 2 genuine native result/export matches | PASS |
| Combined admission | **FAIL**, no real gameplay or Max | STOP |

L2 0/8 and L3 1/11 virtual correct timely response. The sole candidate matched independent L3-E10 **Bell key4**, frame seq1918, actual measured CPU 99.818ms, virtual timestamp 133.504ms after first independent visible Play receipt and within conservative full-credit bound (about 13.0ms margin). No actual key was sent. The other 18 events yielded no timely correct virtual keys. Processed source was the exact sampled actual native RGB sequence with measured CPU replay. Structural cue-only observation is fast; **all-frame** p95 ~2.58ms mostly reflects frames without an active action classification, and cannot substitute for 222–247ms active semantic compute tail. Frame receipt→virtual emission times are replay measurement added to actual original source receipt, not evidence of a real native physical input scoring 1/19. Zero virtual wrong admissions here is achieved by extremely low semantic coverage; no safety/accuracy win over other models, no latency/cost or Skydive victory.

[![Actual source frame of L3-E10 successful virtual semantic cue, no key sent](native-sources/l3/frames/001918.jpg)](native-sources/l3/frames/001918.jpg)

Independent fixed negative queries all held; every missing or excluded fixed-grid point preserved. Guard checks are separate logical receipt/actual dev visual fault injection (including scope/version, expiry, duplicate, invalid key, Ready, cancel/terminal/current context) with zero real input. No actual user goal mutation scored in official game; official native task rules govern as published.

### Actual native no-input exports (not model performance)

Independent developer obtained and verified original visible Results and actual native Save log after frozen source stopped; correct Foley Studio v0.5 Advanced Single Official Agent en, one native round each, not voided, score scale1000. Actual native exported aggregate matched visible result.

| Original native diagnostic | Official score | Hits | Missed | Extra presses |
|---|---:|---:|---:|---:|
| L2 no input | 0/1000 | 0/8 | 8 | 0 |
| L3 no input | 0/1000 | 0/11 | 11 | 0 |

[Independent sanitized native export verification, exact hashes](native-no-input-score.json), [L2 actual native result screen](native-sources/l2/native-results.png), [L3 actual native result screen](native-sources/l3/native-results.png). Raw official native export logs retained locally post-lock with independent exact hashes; raw event sequence/seed/timing withheld from controller and public replay input to avoid leaking deterministic answer data. These native zeros are *only* actual no-input diagnostics, not measured model, layered or direct benchmark scores. All conditional formal planned arms not run, score null; original source official scores distinct from model-free virtual admission. Zero actual model calls, no real key chronology to claim, no equal-delay model diagnostic attempted after failed admission.

## Exact source evidence and reproduction without huge duplicated frame data

[Official visible prompt and rules](official-visible/), [developer visible reference manifest exact hash](dev-reference-manifest.json), [actual development L1/L5 original uncut footage/ref snapshots](dev-sources/), [L2 original uncut no-input movie](native-sources/l2/actual-browser.webm), [L3 original uncut no-input movie](native-sources/l3/actual-browser.webm). Actual browser recordings are uncut native Playwright recordings; no audio captured, no simulated playback, no original wait edited out. Original actual source receipts and SHA manifests, source-before-results and source locks, actual independent raw observer/score/negative query rows and source evidence are public. The raw full sampled JPEG datasets (35.60 + 47.23 MiB) are preserved in ignored local proof folders at `proof/arena38-admission-l2-play` / `proof/arena38-admission-l3-play`.

Instead of committing every full native JPEG, public evidence retains exact whole original JPEGs for all independent grid/positive/terminal frames and every possible current action/baseline observation within ±250ms of every actual observed cue birth: 157 L2 and 207 L3. All 722 + 907 exact actual badge-strip decoded RGB observations are preserved as a lossless prior-frame XOR/zlib byte archive with per-frame source receipt and SHA; no frame interpolation, timing fabrication, or future state. The policy never reads outside this badge strip on non-action frames. Actual original full scene images are preserved whenever prototype matcher could run.

[Archive verification](archive-verification.json) reconstructed all 1,629 exact badge ROI byte arrays, original full JPEG hashes and verified **every actual visible cue state and cue birth exactly equals locked raw output**. All actual action classification windows have exact whole scene pixels. Optional public new shadow replay uses projected-only cue crops as computational carriers (not claimed to be actual full-screen images); explicitly asserts semantic matcher may only receive actual full original JPEG frames. No newly rerun score used in the fixed result; actual CPU timing can vary. Public fixed postlock score recomputation identical counts (original score retained; supplemental rescore corrects active-rate metadata field from independent labels).

~~~powershell
# No provider/model/game input/network required for reproducibility.
python -m arena38_lab.audit_compact --output proof/arena38-new-archive-audit
python -m arena38_lab.score_admission --output proof/arena38-new-fixed-rescore.json
# Optional model-free actual CPU replay, not first locked result or native score.
python -m arena38_lab.audit_compact --output proof/arena38-new-shadow --new-shadow
~~~

The existing original browser runtime remains pinned and actual source proof available locally. All six possible conditional formal arms are [explicitly not_run](formal-not-run.json); no formal level or seed selection after admission failure. The public source score does not hide missing static-tail samples. No more recognition tuning or benchmark gate loops.

## Decision — pivot to actual developer usefulness

Stage36 is the strongest current real-model positive result: developer-confirmed graphical actions can safely continue while actual text Max is pending, direct async matches layered, backend latency is a confound. Lab37 and Lab38 show why current visual autonomy is not sufficient: reliable current event state does not imply correct semantic action, and repeated thresholds would not solve this in a bounded iteration. End this public benchmark feasibility route. Next highest-value work is the **practical supervised cross-app local interaction SDK**, generic visible target confirmation, explicit scope review, current fresh proof, graceful re-confirmation/HOLD, atomic revision/cancel while real Max works, actual native outputs and onboarding tested by developer in two distinct real graphics workflows with fair same-assistance direct async. See [focused implementation proposal](NEXT_SUPERVISED_SDK.md). No broad autonomy claim, no more fragile detector gate.
