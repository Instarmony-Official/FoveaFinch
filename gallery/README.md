# Glass Gallery / 玻璃标本摄影 (Lab 002)

A different workload from the first red/blue paper-bird demo: nine moving **monochrome** specimens vary in shape and interior texture. A user asks for **three ordered exposures**, including corrections, exclusions and reorderings. The agent observes only RGB pixels. It cannot read scene seeds, specimen types, trajectories, true positions or the grader. The experiments compare:
- **Sequence ticket:** one or more model-inferred ordered prefixes; each action is still gated by fresh, local visual evidence.
- **One-step ticket:** the exact same local model and executor, but the model may authorize only one next exposure at a time, then receives its own observation/action history and replans. This baseline does not make a model call every frame and uses the same low-latency controller.

One shared tolerant parser accepts both flat single-pair and nested-list JSON; all enum values are checked. An output with multiple valid pairs can authorize only the first in the step condition. Partial prefixes are allowed in both modes. The scorer checks actual hit, actual species and strict order after input, and is not consulted for subsequent decisions.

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
