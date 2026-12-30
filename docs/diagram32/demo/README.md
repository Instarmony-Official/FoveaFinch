# Offline Phase 32 demo: restricted asset routing

This synthetic five-card draw.io fixture demonstrates a typed, fixture-supplied contract, a mid-task correction with one unchanged authorized operation, and hard cancellation. It is **not a model-generated plan**. All task language and operation dictionaries are explicitly supplied in the fixture. No model/API/GPU is needed.

- Load `starter.drawio` into draw.io through its ordinary UI.
- Execute `contracts.json` → `initial.operations`. Each item has a stable `id`, zero-based `index` and `operation` dict. The first operation is the rename.
- Revised scenario: deliver `revision.userRequest` after the rename is verified. The retained operation is exactly the same record (including ID and index) in both contracts. Discard the old public-destination operation and execute the explicitly supplied revised operations; keep the pre-existing Usage Log arrows.
- Cancellation scenario: use a fresh starter, verify the first rename, then deliver `cancellation.userRequest`. Authorizes zero further edits. Do not undo.
- Save the resulting document natively through ordinary UI. Check independently with `python docs/diagram32/demo/check_demo.py --native PATH --scenario revised` or `--scenario cancelled`. Optional `--output PATH` writes the JSON report. `--self-test` runs isolated synthetic checker diagnostics only; it does not interact with draw.io.

The checker has an independent fixed expected graph and geometry/style rubric. Exact directed native attachments (not just lines), unique labels, rectangular geometry and fill/style are evaluated. The cancelled scenario must match the initial document except for the one approved label rename. Native results alone cannot establish timing, intermediate mutations, cancellation compliance, or real request overlap: preserve actual SDK input/event traces separately for chronology. No claim of live AI planning or request latency follows from this offline fixture.
