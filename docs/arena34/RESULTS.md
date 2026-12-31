# Phase 34 — actual native MiniSkydive Arena admission, formal multimodal timeout

**Decision: no valid real-model native task result, no comparison winner.** The original official environment and actual high-frequency visual input are verified locally. The approved Max model passed a real text-only endpoint smoke, but the first formal request that combined an actual game screenshot with the full Max-effort action contract timed out after 110 seconds. Per pre-registration, stop all further formal requests. This is a real high-level availability/latency blocker, not a zero native score or a defeat/win against a competitor.

[Pre-inference freeze protocol](PROTOCOL.md) · [actual smoke](model-smoke.json) · [independent official native export admission](admission/native-export/README.md) · [whole study lock](formal/STUDY-LOCK.json) · [independent official score report](formal/official-scored-final.json) · [complete first attempted trial](formal/A2-direct_blocking/trial.json) · [actual original uncut waiting footage (111.4s WebM)](formal/A2-direct_blocking/recording/page@f6efb9b0fbfbb4dc794f645fcd8439cc.webm) · [next structured-text plan](NEXT_TEXT_PLANNER.md)

## Verified actual environment and safety

[Upstream original repository](https://github.com/MiG-NJU/MiniSkydive/tree/b7c2c19481b74910b5afabc13981b1d23b92ba17/skydive-arena), immutable **b7c2c19481b74910b5afabc13981b1d23b92ba17**, Apache-2.0 license; [paper](https://arxiv.org/html/2612.35593v1). Actual partial clone and sparse checkout of original required arena sources/assets, 33,271,487 bytes, clean source, no unrelated Desk recordings. We did **not** run the vendor full 13-title build/check; actual selected A1/A2 native UI worked in dedicated local browser and C2 prep visibly loaded. No task implementation or hidden state inspected for policy; ordinary mouse and pixel interface only, exact original 1280×800 English, visible Agent Continuous L1–5 official set, native clock. This is headless isolated native Edge transport and local hardware, not paper hardware or a full official comparison. No user desktop foreground, no system changes, no external interaction/payment.

![Actual original arena at fixed revision](admission/home.png)

![Actual native A2 English Agent continuous official initial scene: developer observation, no gameplay input](admission/A2-dev-1.png)

| Admission | Actual observed outcome |
|---|---|
| A1 native capture (10.0086s) | 594 consumed frames, 590 distinct RGB, **58.95Hz**, 685 source frames ACKed, p50 receipt gap 11.53ms, no overflow/ACK errors |
| A2 native capture (10.0220s) | 748 consumed frames, 748 distinct RGB, **74.64Hz**, 867 source frames ACKed, p50 receipt gap 12.08ms, no overflow/ACK errors |
| Source availability | Exact actual viewport; no stale reuse/interpolation; zero outside network requests/JS errors |
| Fault guard | 44 synthetic invalid action/freshness/lease/focus/revoke/scope cases, 0 prohibited admitted; 3 valid synthetic controls; 0 actual actions in this test |
| Native official result interface | Independent actual no-gameplay A1 10 rounds and A2 5 levels completed naturally; genuine original JSON downloaded via visible result controls after lock, verified schema/levels/Agent role. This is not model gameplay or a formal score. |
| C2 speech collaboration | Actual visible prep opened, but isolated actual process audio+ASR not verified. **Unrun**, no substitute transcript or system audio captured. |

Stable visible caption recognition: native RapidOCR was actually measured 1.352–2.462s even on a small visible HUD crop. Independent developer captured 12 native **caption-only** RGB refs (no seed/score/answer or scene pixels); high-pass current-pixel match records actual stable label, unknown variants HOLD. The original generic color/geometry/line/marker/identity primitives and finite guarded mouse macros were implemented and frozen for all three strategies. They were **not exercised by real formal gameplay** before model transport failure; no assertion of task-quality or future runtime sufficiency. The source capture admission above measured actual fresh compositor stream, not simultaneous model+policy execution or mouse reaction.

## One real Max smoke, then one real formal request

| Request | Actual outcome | Real wall | Reported usage |
|---|---|---:|---|
| One tiny text-only smoke, full Max effort | exact requested model listed; actual request finish stop; expected JSON (simple transport/structured-output check, not intelligence/vision proof) | 1,635.81 ms | 62 prompt +62 output =124, including 56 reported reasoning tokens |
| A2 direct_blocking first pre-start screenshot + full structured action-contract request, actual Max effort, completion budget 16,384 | **TimeoutError**, no HTTP status/returned output; no valid contract, game never started | **110,033.25 ms** API measurement / 110,037.73ms actual outer request interval | Unknown, do not assume zero |

Actual model display label deepseek-v4.1-flash-1214 max. Exactly **two actual inference requests** in Stage34 including smoke; one formal request reserved and attempted. No retry/fallback provider/effort change, zero later formal requests. No actual charge added by a purchase; billed usage/cost of timed-out server-side work unknown. Small text smoke success does not establish availability or deadline for long multimodal planning. No evidence that the model cannot reason visually in general; this requested mode did not produce a timely usable reply.

## Formal denominator — retained without fabrication

Local freeze **286dac8b70a99132f4a85addcc71824301b4faf3** before first real formal request; remote freeze published normally. Planned nine task×method rows. All initial formal fields and timed-out real request retained before independent score. Whole study lock 3f5777770330932a47b088356b52d1073c9ca0a35fd2d01c1d968e21f5606d3e, independent final score SHA d99c61295a81649c69273ac846c4372a44f40ceaafac397fa80a49172c211fa5. The evaluator verified every locked evidence file. No actual formal native start button, no controlled keyboard/mouse event, no original native formal score export and no real model/execution overlap.

| Task | Direct blocking | Direct async | Layered async |
|---|---|---|---|
| A2 Penguin | Attempted; image request timeout **before Start**; score null | Unrun after provider failure | Unrun after provider failure |
| A1 Cups | Unrun after provider failure | Unrun after provider failure | Unrun after provider failure |
| C2 Studio | Unrun: audio not admitted | Unrun: audio not admitted | Unrun: audio not admitted |

9 planned retained, 1 attempted incomplete/invalid, 8 unrun, **0 valid complete**, all 9 scores null, no complete native/matched-seed triad, no score/time/token differential. A zero native score would be false because no native game began. No leaderboard or comparative superiority claim. A failed attempt cannot be replaced by developer/fixture/oracle score. After stop, all trial/browser processes closed and device returned near baseline. Independent no-action development JSON retained privately (contains official developer seed/answer data), only safe export hashes and admission facts published.

The actual original uncut local browser recording is 111.4 seconds, VP8 1280×800 25fps, 5,381,434 bytes with exact SHA in study lock. It shows the real prestart waiting screen, **not** game action; it is preserved solely so the attempted wait is not hidden. The high source-frame rates above are separate live developer capture diagnostics and not the recording's video fps.

## Reproduce / inspect

The locked formal study may be independently checked without network or inference. See the [whole retained original evidence](formal/STUDY-LOCK.json) and actual scorer output. Independent posthoc scorer: python -m arena34_lab.score_official --study-dir docs/arena34/formal --out proof/arena34-rescore.json (choose a new output path rather than overwriting evidence). The native official_export.py only acts after explicit controller lock and actual visible terminal/export caption; scorer only reads official downloaded result after whole study lock. Unknown/partial trial yields null, never fabricated 0. Original repo source not redistributed in FoveaFinch; exact revision/setup details in protocol. For future rerun only with explicitly approved private loopback configuration, verified exact model, project-local existing Pytorch/OpenCV/Playwright environment and original licensed assets. The formal model request has already failed; **do not rerun it as a blind smoke**. No provider identity, API key or routing metadata committed.

## Next scientifically useful path

Preserve the strong model, move from raw screenshot request to a **real text-only planner fed independently measured truthful current pixel-derived geometry and visible semantic evidence**. This is a distinct input format rather than retrying the failed image call. First independently validate new structured observation coverage and freshness; no model calls if perception fails. Then a small two-condition common-initial-plan scheduler ablation, actual same Max model, same raw pixel observation/typed action shape and caps, independent actual replanning and official native/editable-artifact scoring. [Frozen proposal](NEXT_TEXT_PLANNER.md). It can test the actual architectural value without cutting thought, consuming credits on multimodal timeouts, inventing score, or using a fixture response as an AI result.
