# Lab 008 — deadline-aware feasibility gate (development)

Do not change or invalidate Lab 007. Use its pinned MiniWoB++ v1.1, Chromium profile boundary, original official reward and 10s clock. No task HTML, DOM, hidden state, fields, evaluator input or official test outcomes as policy input. New work is isolated to this lab. All browser inputs target the synthetic local benchmark only.

Before any gate observation: profile the common adapter on **development seeds 101/202**, including new click-button and enter-text families; additionally inspect only the previous dev utterances/screens and measure existing frozen raw logs. Independently fixed gate jobs below use 701 and 702, train mode. These are **development**, not held-out ratings; the gate can be iterated on, but preserve every attempt and stop if the 30-minute development allocation is exhausted.

| Family | Gate development seeds | Controls |
|---|---|---|
| click-button (new) | 701, 702 | visible text/button |
| enter-text (new) | 701, 702 | editable field and exact literal |
| click-checkboxes-transfer | 701, 702 | multiple labelled reversible checks |
| form-sequence | 701, 702 | numeric slider + ordinal checkbox + final action |

Eight jobs count all failures, partial rewards, holds and deadline expirations. Gate is at least 6/8 terminal raw +1 **with original timer**, and at least 30 adverse guard tests with zero forbidden primitive emissions. Report original time-scaled reward and raw reward. No selecting favourable scenarios or replacing failed utterances with hand tickets. Capture real frame age, task time, browser transport/poll/decoding, OCR invocation and wall, cache hit/miss, primitives and hold reasons. Fast policy is a bounded general compositional grammar with observable parameters and ambiguity rejection, not a learned agent or task-name-to-answer script. No reading task name/seed by policy. No weakening checks to obtain score. An authorized final submission is allowed only when its complete contract is clear and previous preconditions verified. Freshness must be checked against current pixels after every ordinary primitive, including keys/text; no action on stale/changed target/utterance, deadline, cancellation, malformed or uncertain candidate.

Cache only exact unchanged visible evidence. Do not re-use text if pixels in its recognized crop or other potentially textual region change. Recompute geometry/state from the recent RGB. Profile local OCR and screenshot/poll transport separately; do not label browser API wall as physical input latency.

If gate passes, freeze the revised method and preregister a fresh held-out bounded schedule up to four same-seed pairs per selected task family, A fast direct versus B same fast candidate/observer/verifier plus asynchronous full-thinking 8B. Neither mode receives hidden task data; both use original timers, same limits; strong planner must not bypass the lease, can only propose a narrower authorized next action or hold/revoke, and its late results are explicitly discarded. Count full model waiting/usage after task deadline; no forced reduction of thinking to improve apparent speed. Since strong latency exceeds 10s, equal scores alone cannot demonstrate a high-level model gain. If the gate fails, publish data and stop without running formal tasks.
