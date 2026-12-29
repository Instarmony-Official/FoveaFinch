# v0.1 · Research preview · 29 December 2026

**FoveaFinch is a local-first, screen-evidence coordination experiment.** The research question is whether a full-strength high-level planner can hand off a versioned, bounded finite skill to a quick actuator, instead of paying for a new model decision at every input.

This frozen preview covers Labs 001–007 (external benchmark evidence commit `42544023a29e52be42b0d78c7145949168dccb11`). It is not a production desktop agent; nothing is authorized outside isolated local sandboxes. The user can operate the real browser demonstrations without model weights.

## Start here

1. [Original paper-bird demo](index.html): clone the repository, open the file in a modern browser, play the labelled grammar demo. The grammar path is not a language model. Try a change of goal or stop.
2. [Field Desk](fielddesk/index.html): open locally, inspect the typed contract, confirm it, observe mid-course withdrawal/constraint changes. Stop or Escape at any time.
3. [Garden Dispatch](dispatch_lab/index.html): open locally, review its resource-aware contract, then run the board. Local finite search uses rendered pixels and explicit constraints. This no-model entry is **not** scored model understanding.
4. To use actual local 8B Qwen reasoning rather than an example contract: see [verified model setup](fielddesk/README.md) and [Garden Dispatch](dispatch_lab/README.md). A local appropriate GPU/runtime, Python and ~6.73 GB optional downloaded model are required. The upstream weights/runtime are licensed separately and never embedded in Git.
5. To reproduce published external **data analysis without a GPU**, clone this tag and use the published data:

~~~powershell
python -m pip install pillow
New-Item -ItemType Directory -Force proof | Out-Null
python -m miniwob_lab.score --input docs/miniwob/formal-runs.json --output proof/miniwob-rescore.json
python -m miniwob_lab.chart
python -m miniwob_lab.contact
~~~

The full browser/model replay needs the exact pinned environment in [Lab 007](miniwob_lab/README.md). A separately reproduced run should keep its own outcomes, not overwrite published data. All browser inputs stay inside these pages and official local benchmark HTML; no account, paid API, or system-wide input hook. CPU/GPU electricity and time are real costs.

## Primary result and important counterexample

| Evidence | Sparse decisions | Same-model direct steps | Scope |
|---|---:|---:|---|
| Lab 006, full pipeline success | 4/6 | 4/6 | Real local browser, same 8B budget |
| Lab 006, four matched strict successes | 41.763s, 1,886 output tokens | 346.381s, 16,014 output tokens | Same specified objective; common initial compiler cost charged to both |
| Lab 007, official original 10s clock | 0/4 | 0/4 | Real independently authored MiniWoB++ checkbox-transfer, test-mode seeds; neither returned in time |
| Lab 007, separate nonstandard 300s clock | 1/1 | 0/1 | One same-seed relaxed transfer; **no quality-matched pair** |

[Lab 006 paired data](docs/dispatch/browser-scored.json) · [Lab 006 actual uncut recordings (sparse)](docs/dispatch/D01-sparse-full.mp4) / [(direct)](docs/dispatch/D01-direct-full.mp4) · [Lab 007 full raw data](docs/miniwob/formal-runs.json) · [actual external event snapshots](docs/miniwob/contact.png).

The four quality-matched successes in Lab 006 consumed 87.9% less measured aggregate wall time and 88.2% fewer completion tokens under the sparse strategy. Both shared compiler failures remain reported, and matched analysis is not the all-attempt result. The same design does not yet meet real-world first-decision deadlines: in Lab 007 official-clock attempts, both model paths timed out before any ordinary input. Only 10 of the 48 predeclared external rows were attempted under a bounded stop rule; other families were not reached. There is no claim of equal-quality external savings, task-general intelligence, price superiority over a proprietary service, or a head-to-head against Skydive. The cost figures are locally measured wall time and tokens, not billed dollars.

## Experiment index

| Lab | Research question | Published evidence |
|---|---|---|
| 001 · Paper Birds | Can a real slow model revise a fast capture ticket? | [README](README.md), [timed uncut run](docs/recorded-run.json), [cadence ablation](docs/benchmark.json) |
| 002 · Glass Gallery | Can monochrome visual features and ordered sequence tickets reduce repeated calls? | [Protocol/results](gallery/README.md), [evidence card](docs/gallery/card.svg) |
| 003 · Dynamic Gallery | Can scoped repair revoke stale goals and retain unchanged constraints? | [Protocol/results](dynamic/README.md), [evidence card](docs/dynamic/card.svg) |
| 004 · Intent compiler | Does an independently reviewed or decomposed compiler resolve difficult blind instructions? | [All 120 outputs, only 16–20/40 exact](docs/compiler/holdout-scored.json), [protocol and limits](compiler_lab/README.md) |
| 005 · Field Desk | Does reviewed-contract adaptation preserve legality under real browser dynamics? | [24 real runs and 36 adverse injections](docs/fielddesk/browser-comparison.json), [protocol/results](fielddesk/README.md) |
| 006 · Garden Dispatch | Can a full-thinking planner plus local finite search match stronger repeated reasoning at lower measured cost? | [Independent task freeze and results](dispatch_lab/README.md), [evidence card](docs/dispatch/card.svg) |
| 007 · MiniWoB++ | Does the approach transfer to an independently authored browser benchmark at its native deadline? | [Frozen official/relaxed experiment](miniwob_lab/README.md), [all attempted/unrun rows](docs/miniwob/scored.json), [card](docs/miniwob/card.svg) |

See every lab's README for exact commands, method/seed hashes, dependency versions, and all negative outcomes. Local controlled skills have handwritten visual vocabularies and typed grammars; they are not learned universal policies. The 8B is a real local text reasoning model consuming pixel-derived observations, not an end-to-end vision foundation model.

## Limitations and direction

- Incorrect semantic contracts remain a serious barrier (Lab 004 blind reliability below target); reviewed-contract autonomy is the current boundary.
- Cold model startup and first full thinking are much slower than a reactive loop; the clocks in these experiments are separated and never conflated.
- Exact finite search is a strong control, not an independent intelligent neural agent. Native external deadlines, OCR and browser polling remain bottlenecks.
- The natural next hypothesis is deadline-aware safe **fast candidates plus asynchronous full-budget planner**, with same fast perception/action verification in a direct-control baseline. No action is justified merely by a model being slow; stale responses cannot re-arm a stopped or superseded user task. Safe unambiguous local actions can start; uncertain or irreversible actions hold. Only a fresh predeclared evaluation should support a new held-out claim.
- Not a security sandbox for arbitrary third-party extensions; do not expose servers or allow them to control external sites. [Safety](SECURITY.md) and [third-party terms](THIRD_PARTY.md) apply.

Original code and documentation: Instarmony-Official and FoveaFinch contributors, [Apache-2.0](LICENSE). The independently authored upstream benchmark has its own [MIT license](docs/miniwob/UPSTREAM-LICENSE).
