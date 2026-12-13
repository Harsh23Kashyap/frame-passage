# Syntra controller accounting study

This study asks how the released native minimax controller and its included rate-based heuristic differ in decoded payload and unresolved traffic over a fixed 100-step horizon. The extension is a source-bound accounting and review tool, not a new synthesis algorithm or a claim of improved streaming quality.

The author workspace is pinned at `1291d3e8ee565d9f442abe49f5e75b54bbeefa68`. A private copy adds one JSON serialization statement after each committed step. All other workspace files, controller decisions, objective order, network behavior and constants remain unchanged. Author source and binaries are not included in the public release. The original unmodified default 45-second feasibility run is retained separately and excluded from this cohort.

## Fixed design

- Four authored network settings: capacity C in {10, 40}, buffer B in {5, 40}, all Cartesian combinations.
- Two existing native policies: default minimax and `--sim-max-rate`, with its default probe duration 1. This is the native heuristic, not a newly invented weak baseline.
- Native 100 steps, default objective order, loss tolerance 2, delay tolerance fraction 3, non-ideal simulation. No parameter tuning, horizon changes or trace-driven selection.
- Stable order: ascending C, then B, minimax before rate heuristic. Serial execution, 900-second wall limit per process. A timeout/crash remains a failed/incomplete cell; do not compute a complete-cohort primary result from a subset.
- Two full collections from fresh processes. Timing is recorded but is not a performance benchmark. Scientific traces must agree across collections; log timing and elapsed time are excluded from byte comparison.
- No inference, YouTube workload, codec quality assessment, WebRTC, Mahimahi or Linux video testbed is run. The Rust prototype has a six-step latency constant, horizon 10 and encoder factor 1, which differ from configurations discussed in the paper. The simulator uses maximum feasible service and minimum feasible loss at its fixed C/B, not arbitrary real-world traces.

## Outcomes fixed before collection

Primary: mean paired difference, minimax minus rate heuristic, in cumulative decoded message payload at step 99, equally weighting the four network settings. Sum the `message_length` of each fully decoded frame group in the cumulative receiving ledger, counting a group once. This is payload in native normalized units, not PSNR, VMAF, FPS, bytes on the Internet or human quality. Report every cell and the difference even if negative. No sampling confidence interval is attached to four deterministic authored settings.

Secondary: decoded frame count, cumulative sent/served/lost units, final unresolved units, served units not yet represented by decoded message payload, and the evolution of belief bounds. The native heuristic creates frames differently from the minimax arm; frame count and encoding latency are therefore descriptive and not a clean isolated FEC ablation. Native loss observations are delayed; unresolved units use the observed-loss accounting convention and are not equated to physical queue size.

The independent Python checker imports no runner or author code. It checks all steps, schema and finiteness, monotone cumulative sent/served/observed loss, sent increment equals the serialized action rate, current sent fragments sum to that rate, cumulative receiving lengths equal service, unresolved fragment lengths equal sent minus service minus observed loss, cumulative decoded count equals the fully decoded groups' membership counts, and native rounded CSV projections agree within rounding tolerance. It independently aggregates group payload and produces the paired report from complete validated cells only. Floating serialization is checked with absolute tolerance 1e-7; raw native traces remain authoritative.

## Failures and release

Do not replace a failed cell or change policies based on outputs. If a correction is needed, retain the first run and freeze a prospective amendment. No result is projected into the website before independent validation and fresh reproduction. Publish authored harness, numeric outputs, limitations and source attribution; retain private author-source/build scope separately. Freeze protocol, cohort, runner, checker and source/build manifests in Git before the first cohort process starts.
