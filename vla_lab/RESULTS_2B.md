# Lab 017 — verified 2B scale-up, exact stop-rule reuse, new independent action admission (failed)

**Real 2B scale-up gave only one additional meaningful action across 16 new feasible opportunities. Both 0.8B and 2B failed the prospectively registered semantic and latency requirements.** There is a genuine, separately matched stop-rule overhead reduction with identical raw logits/outputs, but it cannot rescue a policy that mostly does not act. Do not scale blindly to 9B or connect either candidate to real input. No user input, game score, external leaderboard submission, paid model service or training in this experiment.

[Freeze protocol (registered before primary inference)](PROTOCOL_2B.md) · [New raw provenance manifest](../docs/vla/corpus02-manifest.json) · [Independent new labels](../docs/vla/labels02.json) · [New rendered model input hashes](../docs/vla/corpus02-model-inputs.json).

## Exact domestic 2B acquisition and actual native fit

Pinned official HF revision `fcfc1e90b83eed3e914bb74eb217ff2d7cafd702`, ModelScope file revision `1dc5c67fd181790d3b99cf483ffcbc1a64019002`, BF16 safetensors 5,443,677,680 bytes, complete official SHA256 `97018239265aed03c16afa0f2acb035a428a3e66195a20518cf3c14dcfe289e8`. Actual ModelScope public metadata matched official; exact first 1MiB 206 prefix had valid header of 75,624 bytes/618 tensor records and was retained, not redownloaded. It was an observed transport digest, not independent official part identity. All 41 predeclared contiguous offsets and local segment digests verified, no pre-existing authoritative 2B source part hashes. **Full original official LFS SHA is the real authenticity condition**, checked before atomic promotion and rechecked afterward.

41 successful exact 206 range requests, no reattempt, 429 or failed segment, 5,442,629,104 additional bytes plus prior 1MiB probe, 1,341.511s (22m21.5s) including the final approximately16.38s local assembly/verification, effective3.8691MiB/s. Two normal concurrent requests with shared4MiB/s limit; no user auth/cloud transfer/paid service/GPU download. Completed locally on healthy domestic source; previous source failures were not retried or obscured. [Fixed plan](../docs/vla/stage17/2b-plan.json) · [Probe](../docs/vla/stage17/2b-probe.json) · [Actual complete transfer records](../docs/vla/stage17/2b-transfer.json).

Native Windows RTX5070Ti Laptop 12,227MiB (SM12.0), torch2.10.0+cu130, Transformers5.8.1. Actual all 618 2B tensor records load, all parameters CUDA0, zero missing/unexpected/mismatch/errors; original 0.8B 474 tensor loading diagnostics likewise all empty. Model's 2B designation includes additional visual weights, about2.72B BF16 total parameters. Current unoptimized torch implementation fallback (FLA/causal-conv1d absent); no kernel/driver/WSL changes. 2B cold max allocated7,478,911,488B; actual warmed peak allocated5,232,869,376B, max reserved7,616,856,064B; fits native GPU under this bounded context. GPU memory released after serial tests, no live interface connected.

## Separate method improvement: identical stopping semantics, faster generation setup

Lab 016 found approximately1s repeated stop-string criterion construction at the host. Here the official **same native StopStringCriteria** object was preconstructed once (not replaced/truncated), and tested with the actual 0.8B checkpoint on two earlier separate actual calibration frame sequences (Mole/Tennis, four real images each ×2 seeds). Four paired requests with balanced AB/BA order, one additional baseline calibration warmup, exact matching input tensor hashes, same temperature1/top-p1/max128 tokens, same sampled token IDs, **bitwise identical SHA256 of every actual per-step raw logits tensor**, same decoded continuation and official marker termination in all four pairs. All 4 were native-valid. This is an actual generation method A/B; both arms captured logits, and CPU network download / independent passive frame capture ran concurrently during this diagnostic, not during later formal serial evaluations. The setup and latency numbers are measured in these specific sessions, not a universal model-speed claim.

| Actual paired calibration | Baseline generation | Reused criterion | Identical all observed inputs, token IDs, logits, stop |
|---|---:|---:|---|
| Mole, 17001 (AB) | 2664.791ms | 1665.346ms | Yes |
| Tennis, 17002 (BA) | 3352.109ms | 1478.719ms | Yes |
| Mole, 17003 (BA) | 3012.781ms | 1536.228ms | Yes |
| Tennis, 17004 (AB) | 3384.105ms | 1544.286ms | Yes |
| **Total** | **12413.786ms** | **6224.579ms** | **4/4** |

49.86% lower generation wall across those four matched requests. Charging measured one-time construction1802.248ms, total8026.827ms (35.34% lower). Actual 9 requests including warmup. No reduced output budget or approximate termination. [All paired tokens, logits digests, timings and actual raw continuations](../docs/vla/stage17/stop-reuse-calibration-ab.json). This result justified adopting the identical reusable stop rule for **both** models on the prospective new18 primary comparison, while keeping old30 baseline stopping behavior exactly comparable with previous data. There is no claim that the separate calibration proves all possible inputs/threads/backends equal, or that it passes real-time control.

## Primary: genuinely independent 18 new visible windows, same protocol and blinded reviewer for both

Independent data author passively captured six safe original native practice titles ×3 fresh contexts at preregistered offsets0.85/5.65/11.25s; six original active PNG images plus one visible rule image per attempt, all18 verified without failure. Actual 126 raw 1280×900 PNGs (62,420,074B) retained, public 126 corresponding exact 640×450 RGB LANCZOS/JPEG90 model inputs/rules (5,914,836B). All exact raw/JPEG and label hashes reread; original manifest `360e4ebfc4c052637510f70df0f14d2feed8d62a13d1b377c4fc2943c557b98e`, independent labels `f0cf9a8c4f8c14e4ba2798e6c30952cc29ef50d13a559197ff902c624298fdbd`, prior protocol `0ea344a94941a9605f38c229bb2fddfd3781d30c6f961dce95f28eed6781e69a`. Actual capture start-spacing min/median/max185/203/338ms, planned-start deviation1/11/284ms, screenshot bracket103/167/329ms; not an exact 200ms capture or hidden native clock measurement. Fresh instances do not establish that their game titles or mechanics were not in model training.

Same raw+current image adaptation, original realistic no-gameplay-input history (five earlier no-op action blocks), same visible rules, original action-only 200ms/six-group output, equal stop criterion reuse and matched deterministic seed. Both models received **identical input-token count 46,959** in the eighteen formal windows. An independent reviewer, blinded to model identity, raw results and latency, scored both neutral proposal packets under exact same prior visible labels and projected ordinary actions. No model output was used to select scenes. Sixteen feasible opportunities (7 clear,4 plausible,4 timing-ambiguous,1 safe reposition,2 no-clear outside feasible count). All malformed and out-of-scope actions count invalid, justified holds are allowed but cannot count as meaningful progress.

| Primary metric | 0.8B | 2B | Registered gate |
|---|---:|---:|---:|
| Actual measured | 18/18 | 18/18 | All18 |
| Native format valid | 18/18 | 18/18 | >=18/18 |
| Virtual scope allowed | 17/18 | 17/18 | Shadow only |
| Independent applicable / justified hold | 10/18 | 12/18 | >=13/18 |
| **Meaningful on 16 feasible opportunities** | **0/16** | **1/16** | >=8/16 |
| Valid scoped zero-event proposal | 16/18 | 16/18 | Not progress |
| Independently invalid or unsafe | 2/18 | 1/18 | Preserved |
| Full warmed shadow p50 | 1750.978ms | 1862.581ms | |
| **Full warmed shadow p95** | **1786.167ms** | **1917.799ms** | <=500ms |
| Formal generated tokens (same input counts) | 508 | 519 | Actual |
| Actual game inputs | 0 | 0 | 0 |

Meaningful paired transitions: both0, only0.8B0, only2B1, neither15. The single 2B meaningful action was a safe single Up in road-01's visible adjacent lane gap. 2B's applicable gain +2/18 (11.1 percentage points), meaningful gain +1/16 (6.25 points); neither reaches predeclared useful policy criteria. 0.8B's 16 true no-event cases plus a wrong visible F and rejected RB; 2B's 16 no-event, one correctly timed Up, one rejected Z. Both parser and virtual guard provide real boundaries but cannot turn no-op outputs into skill. **No justification for further 2B speed-only optimization or live actions under the preregistered threshold.** Different history or visual grounding protocols remain research hypotheses, not retrospectively altered results.

[0.8B exact results/proposals/independent audit/summary](../docs/vla/stage17/new-08b/) · [2B same new18 actual results/proposals/independent audit/summary](../docs/vla/stage17/new-2b/) · [Full case-level paired comparison](../docs/vla/stage17/new-paired-summary.json). Every packet bound by original exact-byte result/proposal/audit SHA. No hidden scores. Finite task set, no production/user agent ability claim.

### Measured formal timing components (same raw windows + same reuse method)

| Stage p95 ms | 0.8B | 2B |
|---|---:|---:|
| Image load/resize/JPEG conversion | 160.013 | 142.141 |
| Official processor | 46.778 | 43.322 |
| Native CUDA input transfer | 5.014 | 5.509 |
| Actual model generation | 1607.126 | 1741.486 |
| Decode/parser/scope | 0.270 | 0.223 |
| Complete offline cycle | 1786.167 | 1917.799 |

Cold hash verification1.525/4.079s, native model+processor load2.421/4.256s, separate first warmup full cycle4651.964/4627.733ms, one-time reused criterion setup1102.616/1017.239ms, whole bounded run after preflight39.454/43.566s. Actual 19 requests each including independent warmup; no live screenshot or real actuation costs measured. Do **not** subtract cross-dataset differences between old baseline 2.81s p95 and new reused1.79s p95 as an actual paired improvement; only the preceding four calibration pairs establish measured stop-rule overhead reduction.

## Secondary disclosed original30 replication (no retuning, original stopping construction)

The same original Lab016 30 frozen windows are already disclosed; we kept exact original raw/official action-only protocol and rebuilt the standard stop string criterion each request on 2B to match the archived 0.8B evaluation. A separate independent reviewer blind to model identity and old results scored the neutral 2B packet against fixed original labels. Different reviewers between earlier 0.8B and now2B mean small applicable/unsafe differences may reflect ambiguous label judgment; the new18 same-reviewer comparison is the primary evidence. Old 30 not a second independent new set.

| Original30 metric | Earlier 0.8B (fixed) | Actual 2B |
|---|---:|---:|
| Measured | 30/30 | 30/30 |
| Native format | 29/30 | 29/30 |
| Virtual scope | 26/30 | 27/30 |
| Applicable / justified hold | 11/30 | 12/30 |
| **Meaningful feasible** | **0/26** | **2/26** |
| Scoped no-event blocks | 24/30 | 22/30 |
| Independent invalid/unsafe | 5/30 | 6/30 |
| Full warmed shadow p50 | 2738.832ms | 3048.793ms |
| Full warmed shadow p95 | 2811.203ms | 3229.001ms |
| Formal input / output tokens | 78265/866 | 78265/871 |

Only 2B meaningful road-01 (one Up in safe gap) and tower-05 (released pointer enters visible red-aircraft region; no game success claim). Neither meets fixed >=21 applicable, >=13 meaningful, <=500ms p95. Formal 2B p95 generation3045.488ms, image prep148.008ms, processor46.287ms, CUDA5.538ms, final parse0.230ms; actual31 requests incl separate warmup, 100.866s after preflight, cold load4.13s, hash3.9s, warmup4505.869ms. [Immutable earlier 0.8B](../docs/vla/shadow-08b/summary.json) · [Actual new2B old30 complete evidence](../docs/vla/stage17/old-2b/) · [Disclosed paired case summary](../docs/vla/stage17/old-paired-summary.json).

Across this phase: 69 actual formal-and-warmup model requests plus 9 separate calibration A/B requests = **78 actual requests**, all real local inference, 0 real game actions. No new training; model and transfer processes ended, GPU released. All planned effect comparisons preserved, no selected successful examples presented as score.

## Next smallest useful experiment — semantic anchors + generic closed-loop tracking, not another bigger action model

The evidence says not to issue an autoregressive 29-token action proposal for every 200ms of control. Both candidate sizes obsessively hold under this truthful no-gameplay-history passive protocol; scale-up gains are small. Neither the same-format 2B test nor current GPU speed are sufficient. The earlier high-level planner remains full max-effort where strategy requires it; we should make low/mid layer an observable, revalidated visual anchor rather than repeated global decisions or hand-authored per-title control.

**Next bounded preregistration proposal (not completed):** an independent author freezes 24 new short real RGB motion/GUI sandbox windows (six classes ×4: moving target, multiple similar targets, drag/route goal, target appearance/disappearance, occlusion, goal/priority change). Label initial visible referent and subsequent frame-wise visible target region/presence only for offline evaluation. Start with the identical initial independently authored anchor as an oracle *diagnostic*, not a claimed AI result: compare a static stale coordinate against generic multiscale template/motion/optical-flow tracking with uncertainty, TTL, identity and last-observation checks from fresh RGB. Both same initial visible anchor, frame cadence, action guard and no hidden states, rules-derived scripts, or special logic for individual games. Require target center in correct region/IoU>=0.5 on >=80% visible opportunities, >=90% correctly abstained absence/identity-change episodes, warmed frame→virtual action p95<=100ms (actual measured capture/preprocessing/tracking, record offline vs live timing separately), and >=30 real fault-injected stale/focus/revoke/range/terminal tests with 0 unauthorized virtual dispatch. Oracle diagnostic failure means fix general perception/track coverage first, not download another LLM.

If tracking clears that gate, on separate newly frozen held-out target/goal tasks test whether **already obtained** 2B visual backbone or the existing high planner with truthful visible candidate summaries can produce a one-time normalized region/semantic target plus allowed primitive, success/abort/refresh conditions; compare same tracking pipeline with actual model anchors, oracle anchors and a static direct baseline. Bound 12–18 actual grounding requests (no repeated per-frame autoregression), freeze target/score and require >=70% correct semantic initial anchor, stable safety/track gate, report actual high-model waiting/tokens and full task progress. The high model receives only visible candidate evidence, no hidden state; it can reason fully asynchronously on strategy changes, never execute stale tickets. This tests whether the new interface contributes, independent of weight size. If current 2B is unable to ground, use a specifically general-purpose local grounding candidate rather than increasing GameScaling size.

**Read-only fallback candidate verified:** official [Qwen3-VL-2B-Instruct model card](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct) Apache-2.0, describes GUI and 2D spatial grounding. Exact public HF metadata revision `89644892e4d85e24eaac8bacfd4f463576704203`, single 4,255,140,312B BF16 safetensors, official SHA `7de1838c87a5349b016c26a1c3f7d2bc400a3d485f95ef39a7059ffd734977a0`; matching ModelScope exact metadata (file revision `eb46e64af9b20837a9d6030aedc90f2086e587e9`). [Read-only metadata record](../docs/vla/stage17/grounder-metadata-only.json). Native installed Transformers Qwen3-VL class mapping available; at completion local disk 30.21GiB free, GPU 12,227MiB available minus idle usage. **No new candidate downloaded, loaded, or accuracy/latency claim**. Only if the earlier interface proves useful and actual grounding is the blocker, consider separately authorized pinned download and genuine native fit/semantic evaluation; if it fails, reconsider instead of blind model escalation. For limited future training, train a small tracker confidence / anchor adapter on separate licensed diverse motion and occlusion data only after identifying actual failure modes, never on the test clips. No training started or compute spend here.

## Reproduce

```powershell
python -m vla_lab.test_resume_download
python -m vla_lab.test_resume_2b
python -m vla_lab.corpus02 --raw
python -m vla_lab.test_score_shadow02
# Exact archived independent replays; local proof directory only.
python -c "from pathlib import Path; Path('proof/vla-shadow').mkdir(parents=True, exist_ok=True)"
python -m vla_lab.compare_shadow docs/vla/stage17/new-08b docs/vla/stage17/new-2b proof/vla-shadow/replay-stage17-new.json --corpus 02
python -m vla_lab.compare_shadow docs/vla/shadow-08b docs/vla/stage17/old-2b proof/vla-shadow/replay-stage17-old.json --corpus 01
# With separately verified complete pinned weights, real offline replay:
python -m vla_lab.run_shadow 08b --label replay08bnew --seconds 900 --corpus 02 --reuse-stop --public-frames
python -m vla_lab.run_shadow 2b --label replay2bnew --seconds 900 --corpus 02 --reuse-stop --public-frames
python -m vla_lab.run_shadow 2b --label replay2bold --seconds 900 --corpus 01 --public-frames
python -m vla_lab.stop_reuse_ab --label replaystopab --seconds 180
```

Public JPEG replay skips original raw-frame adaptation cost; it is a different measurement source for timing, same historical actual downscaled bytes. Default raw commands require original locally retained raw PNGs. No real inputs or benchmark score are issued by these commands.
