# Extension protocol — 29 November 2026

This follow-up was requested after the original proposal study was completed
and merged. It is a new, predeclared extension informed by the earlier results,
not a retrospective replacement for the original final evaluation. The user
selected the full extension before any new generation. The executable plan is
`configs/extension.json`; freeze its code and commit before execution.

## Questions and fixed comparisons

1. Does the observed AB2-25 quality–latency trade-off persist across three fresh
   10,000-image balanced repeats at CFG 3? Compare Heun-50, Euler-25 and AB2-25,
   exactly as frozen by the earlier selection. Report every repeat's FID,
   FID/reference ratio, latency, speedup and observed target outcome, plus
   descriptive mean, sample SD and range across the three repeats. The target
   remains speedup at least 2 and observed FID/reference at most 1.10. No
   candidate, seed, schedule or threshold will be selected using these results.
2. Does changing guidance expose a failure of the low-cost methods? Generate
   2,000 balanced paired images/configuration at CFG 1 and CFG 5, using the same
   noise IDs and labels for both guidance conditions. Each condition contains
   its own Heun reference. These are exploratory stress checks, each with only
   one repeat. They cannot establish guidance-wide robustness or an optimal
   CFG, and they are not pooled with the primary repeats.

The primary blocks use seeds 20301106, 20321106 and 20341106; their inclusive
ranges end at 20311105, 20331105 and 20351105. The exploratory paired block uses
20361106–20363105 at both CFG values. Block ranges are disjoint from each other
and from the original study/pilot. The repeated exploratory noise range is
intentional pairing across guidance, not an independent repeat. Every solver
within a stage receives identical saved noise seeds and class labels.

## Controls and execution

Keep JiT-B/16 ImageNet-256 first EMA, the original checkpoint SHA-256, pinned
official sampler files and evaluator/statistics, bf16, batch 4, CFG interval
(0.1,1.0), t_eps 0.05, uniform schedules and disabled compile/TF32. Euler/Heun
retain official parity; AB2 remains explicitly additional. Guidance is the
only changed model setting in the exploratory block. Network-pass accounting
and synchronized sampler timing retain the original boundaries, excluding
loading, noise/transfer, hooks, warm-up, saving, metrics and shutdown.

Use two warm-ups and seven randomized timing rounds for each stage. Latency is
amortized batch cost, not batch-1 latency. Heun-50 uses 99 guided velocity
evaluations and 198 actual forward calls/batch (198 sample-equivalent
passes/image); Euler/AB2-25 use 25 and 50 respectively. Keep full raw timing
records, allocated-memory peaks and paired images. Qualify dependencies, CUDA,
pretrained parity and GPU metric extraction before generation; audit images,
receipts, clean worker shutdown and CUDA health after each generation/metric
stage. Stop on failure. Never silently skip a configuration or repair a partial
run in place. New attempts preserve older directories.

The total is 102,000 new PNGs: 90,000 primary and 12,000 exploratory, plus
untimed qualification and timing overhead. Based on previous measured batch-4
throughput, execution is estimated at roughly four hours; this is an estimate,
not a new timing result. Existing disk capacity is sufficient. No training or
new checkpoint is needed.

## Interpretation and records

Evaluate equal counts within each stage with the same pinned official FID
pipeline. GPU feature extraction and CPU covariance calculations remain
outside sampler timing. Do not compare raw 10,000-image FID to the earlier
5,000/2,000-image FID as an improvement in the model. Three-repeat SD is
descriptive, not a confidence interval or a population quality guarantee.
Report all outcomes, including target misses and guidance failures. The
exploratory comparisons must be labeled separately and have no repeat SD.

Larger counts and extra repeats address sensitivity to sampling, but do not
remove model-dependent finite-sample FID bias. This extension does not claim
FID-infinity, official 50,000-image evaluation, new-model generalization or a
comparison against implemented DPM-Solver++/AYS. See the primary sources:
[Chong and Forsyth, CVPR 2020](https://arxiv.org/abs/1911.07023) and the
[official JiT evaluation](https://github.com/LTH14/JiT#evaluation).

Commit batches: (1) this protocol and plan, (2) validated execution and analysis
code plus regression checks, (3) completed audited evidence snapshots, and
(4) final interpretation/documentation. Run GPU workers from a frozen clean
worktree so publishing evidence cannot change their recorded source identity.
Keep raw images/checkpoints local and publish compact receipts, measured
tables/figures and selected grids. Preserve the original deck; any later
presentation update must be a separate artifact and commit. Push the batches
and merge with their individual history retained.

Operational amendment, 30 November: decision 002 documents a false editable
package metadata mismatch and the explicit import of the first repeat's fully
completed generation into a new attempt. Its execution source, raw timings,
images and original records remain preserved. No scientific condition, count,
seed, selection rule or target changed; no FID result preceded the amendment.
