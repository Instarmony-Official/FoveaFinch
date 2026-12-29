# Contributing
FoveaFinch is an early, screen-only paper-bird sandbox. A useful first PR adds a reproducible visual perturbation, a held-out instruction, or a planner adapter that exposes its real cost.
- Keep the environment, evaluator and agent separate. The agent may see rendered pixels, explicit user intent and its own ticket; never actor positions, the RNG seed or answers from the evaluator.
- Include seed, task text, sampling frequency, cancellations, misses, false positives, number of model invocations, and wall-clock versus simulated time. Compare on identical inputs.
- Keep input fenced inside the toy scene. Retain Esc, blur, visibility and offline stop behavior. No global desktop control, online game automation, account actions or arbitrary code tools.
- Inference should not require a paid API. Keep model weights under their own licenses, outside git. Do not attach credentials, private screenshots or local identifying paths to an issue.
- Tests use isolated headless Chromium. Do not attach to a personal Chrome profile. Explain limitations, negative results and model provenance.
