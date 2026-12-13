# Frame Passage

A native controller investigation and a local packet-accounting tool, following *Syntra: Synthesizing Cross-Layer Controllers for Low-Latency Video Streaming* by Jia Pan, Anup Agarwal, Işıl Dillig and Venkat Arun (NSDI 2026).

The reproduction attempt exposed a problem in the artifact's included rate heuristic: its probe branch could declare a send rate larger than the fragments it described. This repository preserves the failed comparison, captures the offending actions, and tests a narrowly scoped bookkeeping correction. The correction is partial. It does not establish a new synthesis algorithm or reproduce the paper's video-quality evaluation.

## What happened

Four fixed network settings combine native capacity 10 or 40 with buffer 5 or 40. The original minimax controller completed all 100 planned steps in each setting. The original rate heuristic stopped after three committed steps in every setting, leaving the registered payload comparison undefined.

The diagnostic captured the next action before the assertion. Its declared rate was 3 but described fragments summed to 1 in the C10 settings; the corresponding values were 5 and 1 in the C40 settings. These are normalized native quantities, not measured Internet traffic losses.

The candidate keeps the native probe-rate calculation and makes the fragment/backlog lengths agree with it. It completed both buffer-40 settings. The buffer-5 settings stopped after 67 and 75 committed steps with rational-arithmetic `denominator == 0` errors. Their later cause is not established. Both diagnostic collections replayed exactly on traces, pre-commit inputs, network actions and non-timing CSV fields.

| Capacity | Buffer | Original minimax | Original heuristic | Probe correction |
|---|---|---|---|---|
| 10 | 5 | 100 steps | Stopped after 3 | Stopped after 67 |
| 10 | 40 | 100 steps | Stopped after 3 | 100 steps |
| 40 | 5 | 100 steps | Stopped after 3 | Stopped after 75 |
| 40 | 40 | 100 steps | Stopped after 3 | 100 steps |

This is an execution-completion table. It is not a payload or video-quality ranking. The condition for the amended complete candidate-versus-minimax payload comparison was not met, so that aggregate is not computed.

## Use the application

The interface exposes each saved trace separately. Stopped runs end at the last recorded point. Select a network and policy, inspect the packet and decoded-group ledger, attach a local review note, and export a source-hashed record.

The local checker accepts either a compatible trace array or a pre-commit action. For a proposed action, it checks whether the declared rate matches the described transmitted fragment lengths. For a trace, it checks the documented counter and frame-ledger invariants. A passing accounting check does not prove network feasibility, deadlines, codec behavior or controller correctness. Input stays in the browser.

The browser action engine was checked against all 358 captured diagnostic actions and identified exactly the four original rate/fragment mismatches. The two-step authored example is a checker illustration, separate from the research records.

## Evidence and qualifications

- `PROTOCOL.md` and `FREEZE.json`: original eight-cell comparison, frozen before collection at `ec705e5`.
- `AMENDMENT_01.md`: correction for two belief fields omitted by the native serializer; original checker failure retained. Six shared belief fields remain cross-checked. Queue-bound CSV fields are only checked for finite ordered values and fresh equality, not independently against JSON.
- `AMENDMENT_02.md`: prospectively registered diagnostic and candidate. Source protocol `201e740`; diagnostic binary freeze `dbf7745`.
- `PROBE_ANALYSIS_CORRECTION.md`: distinct candidate arithmetic failures, corrected reporting, and the negative result preserved.
- `PROBE_CHECKED_V2.json`: independent diagnostic report, complete and partial records, and replay evidence.
- `qa/probe-scientific-seal.json`: hashes of the preserved diagnostic records and analysis files.

The original fresh replay is terminal and independently checked. All eight execution states, native traces and non-timing CSV fields agree; the four heuristic failures replayed as failures. This is execution reproduction, not completion of the original payload comparison. No original primary result is available.

The author artifact is pinned at `1291d3e8ee565d9f442abe49f5e75b54bbeefa68`. Its Rust prototype uses horizon 10, latency constant 6 and encoder factor 1, rather than every configuration of the full paper system. The native simulator chooses maximum feasible service and minimum feasible loss for fixed capacity/buffer; these four authored settings are not real network traces. Compilation and collection runtimes include local instrumentation and are not performance benchmarks.

The full Linux/WebRTC/Mahimahi/YouTube video workload was not run. No PSNR, VMAF, real-time streaming or general reliability improvement is claimed. The paper explicitly discusses discretization, finite lookahead and unverified distillation; those are prior qualifications, not findings of this investigation.

## Sources

- [Final NSDI paper](https://www.usenix.org/system/files/nsdi26-pan.pdf)
- [Pinned author artifact](https://github.com/tonyPan123/syntra-experiment/tree/1291d3e8ee565d9f442abe49f5e75b54bbeefa68)
- `PAPER_READ_COVERAGE.json` and `FINAL_VERSION_RECONCILIATION.json`: complete author/final-text reading coverage; rendered appendix page inspected separately.

Original author source and binaries are kept separate from the authored analysis and site. Attribution and the source revision remain explicit.
