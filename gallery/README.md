# Glass Gallery / 玻璃标本摄影 (Lab 002)

A different workload from the first red/blue paper-bird demo: nine moving **monochrome** specimens vary in shape and interior texture. A user asks for **three ordered exposures**, including corrections, exclusions and reorderings. The agent observes only RGB pixels. It cannot read scene seeds, specimen types, trajectories, true positions or the grader. The experiments compare:
- **Sequence ticket:** one or more model-inferred ordered prefixes; each action is still gated by fresh, local visual evidence.
- **One-step ticket:** the exact same local model and executor, but the model may authorize only one next exposure at a time, then receives its own observation/action history and replans. This baseline does not make a model call every frame and uses the same low-latency controller.

One shared tolerant parser accepts both flat single-pair and nested-list JSON; all enum values are checked. An output with multiple valid pairs can authorize only the first in the step condition. Partial prefixes are allowed in both modes. The scorer checks actual hit, actual species and strict order after input, and is not consulted for subsequent decisions.

## Actual result / 实测结果

Same warmed Qwen3-4B-Instruct-2507 on RTX 5070 Ti Laptop, eight paired goals, eight independent scene seeds, three requested exposures each. [All 16 completed/failed episodes](../docs/gallery/robust-comparison.json) · [machine/software versions](../docs/gallery/environment.json) · [summary](../docs/gallery/summary.json).

| Metric | Sequence ticket | One-step ticket |
|---|---:|---:|
| Entire tasks completed correctly | **8/8** | 5/8 |
| Correct ordered exposures | **24/24** | 20/24 |
| Model invocations | **8** | 24 |
| Input tokens | **2,111** | 6,859 |
| Output tokens | 161 | 192 |
| Total measured model time (all attempts) | 60.75 s | 63.72 s |
| Total model time / completed task incl. failed work | 7.59 s | 12.74 s |
| Local visual/render host work (all attempts) | 20.38 s | 24.61 s |

**批量票减少了 66.7% 的模型调用、69.2% 的输入 token，同时整组正确完成率由 5/8 提升至 8/8。并没有全面证明更快：** in the five pairs completed by both, sequence needed 38.16s model time vs 40.47s, but 73.26s simulated completion time vs 68.73s, and was faster in only 2/5. Motion opportunities and the longer batch response can offset model-call savings. These small local samples are not dollars, energy, human vision, or Skydive metrics.

The remaining step errors were genuine semantic choice/repetition mistakes (tasks 2, 6 and 7), not invalid JSON. The experiment was iterated to avoid bias: [initial nesting rejection diagnostic](../docs/gallery/initial-parser-diagnostic.json) was followed by [canonical-value test](../docs/gallery/strict-canonical.json), then **both** policies received safe alias normalization plus field-order recovery. The original strict-value result was 8/8 vs 4/8; the robust result above gives the baseline the benefit of harmless corrections. No abort or failure removed from the report.

**Visual generalization inside this synthetic family:** [640 held-out frames](../docs/gallery/vision.json) (40 seeds, four times, four appearance conditions) produced all 5,760 correct shape/texture/position matches and all 640 correct rail locations. Appearance conditions are mild dimming (.92 brightness), Gaussian blur (.6 radius), JPEG quality 62 and raw; not black-box object recognition, crowded scenes or real imagery.

## Run

Use the repository's locally installed Qwen3-4B model; optional local dependencies are specified in `requirements-gallery.txt` at repository root.

~~~powershell
python -m gallery.tests
python -m gallery.vision_eval
python -m gallery.experiment --pairs 8
# Additional common normalization (known synonyms and unambiguous swapped fields)
python -m gallery.experiment --pairs 8 --allow-aliases --name gallery-robust.json
python -m gallery.replay --pair 0
~~~

The first three commands write raw diagnostics in `proof/`. Replay requires FFmpeg, uses the recorded events and seed **after** evaluation, and is not a recording of live inference. Both panels play the measured-inference, time-accounted simulation; no actions are fabricated to look faster. `--speed` sets a visibly disclosed replay multiplier.

Method: 90-second scene budget. For each independent model invocation the scene clock advances by measured wall-clock model time (tokenization, generation, decoding), without allowing a click while the model is outstanding. Visual-host computation is separately logged; this is **not end-to-end wall-clock simulation of browser/network input**. During active execution, cadence is adaptive and same for both. Both policies warm the same model in one process; pair order alternates. Cold model load and warmup are logged separately. Budget counts one model response per invocation, real measured generation time and token counts. We report failures and waits, not only the successful frames.

Visual check: apart from benchmark episode seeds, 40 held-out seeds at four times, each evaluated raw, dimmed, lightly blurred and JPEG-compressed. The evaluator alone knows actual specimens and coordinates; it matches observed centroids to the nearest ground truth and scores both shape and interior texture.

Limitations: independently rendered synthetic lanes, a fixed vocabulary of geometry/texture, no overlaps or occlusion, no general-purpose recognition or physical input; simple ordered collection is amenable to preplanning. Ticket mode is not guaranteed superior when the environment or intent changes; serial policy can respond to new evidence. No direct comparison with Skydive, paid API or real-world control.
