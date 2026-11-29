# Held-out JiT evidence — 29 November 2026

Both frozen final repeats completed: **30,000 pretrained images**, three configurations × 5,000 images × two independent seeds. Generation and Inception feature extraction used the RTX 5080. All generation/metric workers exited cleanly and passed separate CUDA health probes.

| Configuration | Passes/image | FID repeat 1 | FID repeat 2 | Speedup repeat 1 | Speedup repeat 2 |
|---|---:|---:|---:|---:|---:|
| Heun-50 | 198 | 9.149 | 9.136 | 1.000x | 1.000x |
| Euler-25 | 50 | 10.576 | 10.654 | 3.951x | 3.940x |
| AB2-25 | 50 | 9.631 | 9.614 | 3.945x | 3.937x |

AB2's FID/reference ratios are 1.0527 and 1.0523: it meets the observed speed/quality target in both repeats. Euler's ratios are 1.1561 and 1.1662, outside the observed 10% limit. These are preliminary finite-sample findings, not a population-level guarantee. Both sample counts and the two seed ranges were frozen before final generation.

Timing is synchronized sampler time with noise and labels already on GPU. It excludes loading, RNG/transfers, warm-up, instrumentation, saving, metrics and shutdown. Per-image latency is amortized batch-4 time; compilation and TF32 are disabled. Both candidates use 25 guided evaluations, 50 actual batch forward calls and 50 sample-equivalent passes/image. Heun-50 uses 99 guided evaluations, 198 actual forward calls per batch and 198 sample-equivalent passes per image.

## What is included

- `final-1/` and `final-2/`: original manifests, paired IDs/classes/seeds, timing repetitions, summaries, pinned FID reports, selected paired grids, audits and original image receipts.
- Root study/selection/worker JSON and qualification directories: frozen settings, parent-selection digest, source identities, worker exits and CUDA follow-up evidence.
- `figures/`: measured PNG/SVG/PDF figures, all measurements, paired final ratios and descriptive repeat summaries. Error bars are repeat SD, not confidence intervals.
- `intermediates/`: untimed raw conditional clean predictions for the first four fixed IDs. These are clipped for display. Their final images matched the original saved PNGs exactly; they are not ground truth or additional quality scores.
- `presentation-slides/`: previews of the [updated six-slide PowerPoint](../../jit-sampling-efficiency/presentation-20261129.pptx). Only its last slide contains measured result numbers.

The [historical archive](../2026-11-05/README.md) retains the pilot, uniform screen and negative schedule-validation results. Compare methods within an equal-count stage; do not treat the difference between 2,000-image and 5,000-image scores as an improvement in the unchanged model.

## Provenance and full samples

Benchmark and capture implementation: `141220bd9e38c0bbe4437793105bf89d62d07169`. The full source identity stayed unchanged during execution. Controller hardening was developed in an isolated worktree and merged afterward; the numerical samplers and generation/timing code did not change. Checkpoint SHA-256: `4ebcf24698748548d13bef1b4c3b26c72c6ec2bc633002b3f558697920cb2695`. Official source/evaluator/statistics revisions and full installed-package snapshots are recorded in the manifests.

Full originals are preserved at `/mnt/research/jit-sampling/results/study-20261129-001/`; captures at `/mnt/research/jit-sampling/results/intermediates-20261129-001/`. Raw sample PNGs and checkpoint are intentionally outside Git. The per-run image receipts refer to those full original directories; they cannot be fully checked against this compact copy. `archive.json` records checksums for the compact files included here and excludes its own checksum.

From the project environment, verify the compact archive with:

```python
from jit_pilot.provenance import verify_receipt
verify_receipt('docs/experiment-artifacts/2026-11-29', 'archive.json')
```

See [the result interpretation](../../experiment-results.md), [implementation plan](../../implementation-plan.md), [research log](../../research-log/2026-11-29.md) and [literature/metric limitations](../../literature.md).
