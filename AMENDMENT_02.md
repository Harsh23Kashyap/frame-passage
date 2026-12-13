# Probe accounting diagnostic and candidate correction

The original registered payload comparison remains incomplete and its primary remains undefined. Four unmodified minimax cells completed; the included rate heuristic failed after three recorded steps in all four settings. Amendment 01 corrected an omitted-field assumption in our checker and continues the same planned fresh replay. Nothing in this document replaces those records or presents a repaired heuristic as the original one.

## Source hypothesis, fixed before diagnostic execution

The native `SimStrategy::get_rate` probe branch computes `max(min_c-max_q,1)` as the action rate, but constructs a sent fragment of length 1 and backlog of `min_c-1`. When the computed action rate exceeds 1, the described transmitted fragments cannot account for the arrival increment. This is a source hypothesis about the included heuristic, not a defect claim about Syntra's full video pipeline or the published minimax algorithm.

A separate private workspace adds pre-commit action and network JSON logging while preserving the native assertions. It builds two named binaries. The original-diagnostic binary changes only logging. The candidate binary additionally makes the probe fragment length equal the already computed native action rate and backlog equal `min_c-rate`. It does not change how that rate is chosen, the non-probe branch, network model, objective, minimax search, initial state, horizon or encoder. No assertion is removed.

## Fixed execution and tests

Use the same four network settings C10/40 ×B5/40. Only the native rate policy is run in the diagnostic binaries. Run original-diagnostic then candidate for each setting, ascending C/B, serial, 100 steps each, 60-second limit per process. Repeat the complete eight-cell diagnostic from fresh processes. Retain failures, partial traces and all original data. No parameter tuning or repair revision is allowed based on these outcomes under this amendment.

Primary diagnostic outcome: count of four candidate cells completing 100 steps and passing independent accounting, compared with the original-diagnostic cells. Report every setting; this targets an explicit invariant and is not a statistical or general performance improvement claim. For each original failure, inspect the last pre-commit action and independently calculate `action rate - sum(sent fragment lengths)`. The hypothesis is supported only if the failed action has positive mismatch, earlier committed actions are consistent, and the native assertion failure is retained. Other failure mechanisms remain possible and must be reported.

The candidate must pass all original counter/frame invariants through the schema-corrected checker. Fresh diagnostic traces, pre-commit actions and non-timing CSV fields must match; original-science seals and original traced binary must remain unchanged. Synthetic known-answer and corruption tests remain required. Queue CSV fields retain Amendment 01's limited check; they are not independently validated against JSON.

Secondary, only if every candidate cell is complete and the original minimax cells have passed fresh replay: display candidate versus original minimax decoded-payload trajectories and final payload differences as a new, explicitly amended comparison on these reused deterministic settings. Do not retroactively fill the original primary or imply held-out evaluation. The correction can improve bookkeeping without improving delivered payload; report negative/tied comparisons unchanged.

The application may explain the original incomplete study and diagnostic evidence after both are independently checked and replayed, clearly labeling original failures, candidate corrections and unavailable results. It must not erase the original failed primary gate or claim a complete original experiment. Any publication projection requires a separate explicit audit of these states.
