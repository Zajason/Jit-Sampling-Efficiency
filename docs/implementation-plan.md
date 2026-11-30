# Implementation and testing plan

Scope: the current proposal and frozen selection from 5 November 2026. This is an inference experiment with one pretrained JiT-B/16 checkpoint, not model training. The proposal and the predeclared selection protocol remain authoritative for the scientific question.

## Code responsibilities

| Component | Responsibility |
|---|---|
| `accounting.py` | One definition of solver steps, guided evaluations, actual calls and sample-equivalent work |
| `schedules.py`, `samplers.py` | Strict grid validation, official Euler/Heun, explicit variable-step AB2 addition |
| `config.py` | Validate settings, additions and disjoint sample-noise ranges before CUDA execution |
| `upstream.py` | Verify pinned official files and load the exact first-EMA checkpoint |
| `provenance.py` | Atomic JSON, checkpoint/source/environment identities and per-file SHA-256 receipts |
| `lifecycle.py`, `preflight.py` | Bound subprocess execution and shutdown; qualify real CUDA, model parity and GPU metrics |
| `run.py` | Untimed call-count checks, warm-up, randomized synchronized timings, paired generation |
| `audit.py`, `fid.py` | Independently validate datasets/timings and pinned GPU FID evaluation |
| `analysis.py` | Missing-data handling, measured Pareto points, paired final ratios and repeat summaries |
| `run_study.py` | Sequential stages, immutable selection, strict reuse of complete matching stages |
| `export_study.py`, `capture_intermediates.py`, `archive_results.py` | Measured figures, untimed checked trajectories, compact GitHub evidence |

## Execution order

1. Check installed dependencies, official snapshot and checkpoint. Run unit tests, then real GPU probes including clean process shutdown. Analytic tests and qualification probes never count as benchmark results.
2. Audit the existing uniform screen and schedule validation. Import their frozen finalists rather than selecting again on final seeds.
3. Create a new study directory. Before any generation, save the plan, source identity, parent-selection digest and nonoverlapping seed ranges.
4. Run two independent 5,000-image repeats on CUDA: Heun-50, Euler-25, AB2-25. Use batch 4, bf16, CFG 3.0, seven randomized timing rounds and two warm-ups. After generation, verify every PNG and its receipt; require a clean worker exit and a separate CUDA health probe. Then calculate FID on the GPU and repeat the exit/health checks.
5. Audit final metrics and publish each repeat's measurements, FID/reference ratios and observed target outcomes. SD across two repeats is descriptive, not a confidence interval. Missing FID remains missing; one repeat has no estimated repeat SD.
6. Capture conditional clean predictions outside timing, requiring their final images to match saved outputs exactly. Export figures and compact evidence to a new dated Git archive. Full sample PNGs and checkpoint stay on the research disk.

Sampler timing starts with noise and labels already on GPU. It includes network and solver work, and excludes loading, RNG, transfers, warm-up, instrumentation, image saving, metrics and shutdown. Per-image time is batch-amortized time.

## Tests and acceptance

Use `python -m unittest discover -s tests -v`. CPU tests cover official analytic parity, AB2 convergence, schedules, paired seeds, checkpoint loading, validation, accounting, corrupt/missing artifacts, metric provenance, partial analyses and worker crashes/timeouts. GitHub Actions runs this CPU suite. Opt in to real pretrained CUDA checks with `JIT_RUN_GPU_TESTS=1`; these are distinct from CPU tests and require the official checkpoint and pinned metric dependencies.

Accept a stage only with complete artifacts, validated settings/counts, finite measurements, verified hashes, clean worker exit and a successful subsequent CUDA probe. A worker stuck after saving output stops the study. Preserve partial directories; start a new attempt if incomplete or incompatible. `--resume` only accepts complete audited stages with identical study source, checkpoint, plan and environment; it does not repair partial stages or reuse old source implementations.

## Notes and scientific claims

- `docs/research-log/`: dated execution notes, commands, outcomes, blockers and next actions. Append new evidence; preserve historical notes.
- `docs/decisions/`: durable choices and their reasons, with superseding decisions linked if needed.
- `docs/experiment-protocol.md`: frozen methodology, selection rules, controls and seed assignments.
- `docs/experiment-results.md`: readable measured findings and limitations; link underlying evidence.
- `docs/claims.md`: claims mapped to evidence and remaining uncertainty.
- `docs/literature.md`: primary sources, methodological motivation and boundaries of comparison.
- `docs/jit-sampling-efficiency/`: proposal, editable source, presentation and outline. Keep the presentation at approximately six slides with only one page of preliminary numbers as requested.

Literature framing remains that of the proposal: JiT supplies the model; DPM-Solver++ motivates efficient integration; Align Your Steps motivates schedule allocation. This implementation does not implement or benchmark those papers' methods. Its differentiating contribution is a controlled JiT comparison with actual compute accounting, paired inputs, held-out schedule selection and measured GPU latency. AB2 is an existing method, not a claimed new solver.

Commits separate infrastructure from measured evidence. Finish and commit executable code before a long run; source hashes and commit IDs identify the implementation. Never overwrite a completed run or put downloaded weights, caches or the entire sample corpus in Git.

## Separately predeclared extension

The follow-up is governed by `docs/extension-protocol.md` and
`configs/extension.json`, retaining the original study above as historical
evidence. `extension.py` validates the frozen cohorts and separates primary
repeat statistics from exploratory guidance. `run_extension.py` supervises the
new stages; `export_extension.py` audits and publishes complete or explicitly
pending snapshots. `environment.py` compares raw recorded dependencies while
checking actual imported execution source independently of live editable
checkout metadata. `recovery.py` copies only fully completed audited generation
under decision 002's exact source/dependency rules, preserving original records.

The suite now contains 64 tests, including opt-in real pretrained GPU checks.
Run the full suite before execution; data and presentation-only changes receive
their relevant checksum, numerical and rendering checks. Keep GPU execution in
a frozen worktree while publishing separate evidence batches. The
[extension commit map](extension-integration-history.md) links the implementation,
actual comparison bug, regression fix, recovery and measured results. Do not
pool cumulative snapshots, different image counts or guidance conditions as
independent primary repeats.
