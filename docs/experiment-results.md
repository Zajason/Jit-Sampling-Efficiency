# JiT sampling experiments — completed study and extension

Status: pilot, uniform solver screen, schedule validation, both original final evaluations and all five extension stages completed. The new final study ran on CUDA on 29 November 2026 and passed image/timing/FID audits and independent post-exit CUDA checks.

**The original study generated 70,384 pretrained benchmark images:** 40,384 in the historical pilot/screen/validation and 30,000 in the two new held-out repeats. Official upstream files and FID statistics match their pinned hashes. Full sample sets remain on the research disk; compact evidence is archived in Git.

## Completed extension — 30 November 2026

The separately [predeclared extension](extension-protocol.md) has completed all
90,000 primary images: three independent 10,000-image repeats per method at CFG 3.
Both paired CFG 1/5 exploratory checks are accepted, adding 12,000 images.
The extension has 102,000 unique benchmark outputs; including the original
study, the project has 172,384. Recovery copies are not extra independent images. The first generation
was preserved across a controller-only editable-metadata mismatch and audited
into a new attempt before FID; see [decision 002](decisions/002-editable-environment-and-generation-recovery.md).

| 10,000-image repeat | Method | Sampler ms/image | Speedup | FID | FID/reference |
|---|---|---:|---:|---:|---:|
| 1 | Heun-50 | 259.695 | 1.000x | 6.03959 | 1.00000 |
| 1 | Euler-25 | 65.353 | 3.974x | 7.66653 | 1.26938 |
| 1 | AB2-25 | 65.917 | 3.940x | 6.66023 | 1.10276 |
| 2 | Heun-50 | 260.481 | 1.000x | 6.09489 | 1.00000 |
| 2 | Euler-25 | 65.075 | 4.003x | 7.66403 | 1.25745 |
| 2 | AB2-25 | 65.831 | 3.957x | 6.65370 | 1.09169 |
| 3 | Heun-50 | 258.236 | 1.000x | 6.03607 | 1.00000 |
| 3 | Euler-25 | 65.079 | 3.968x | 7.68039 | 1.27242 |
| 3 | AB2-25 | 65.150 | 3.964x | 6.63006 | 1.09841 |

AB2 **meets the combined target in two of three repeats**. Its first ratio
is 1.102762770, just above 1.10; the other two are 1.091686486 and 1.098406192.
Euler misses in all three. AB2 has lower observed FID than equal-cost Euler in
every repeat, with roughly 3.95x sampler acceleration versus Heun. The quality
margin straddles the frozen threshold; do not hide the first miss with an average
or tune on these outcomes. This qualifies the earlier 5,000-image evidence.

Across-repeat summaries below are mean ± sample SD [minimum, maximum]. These
are descriptive statistics across three repeats, not confidence intervals.

| Method | FID | Sampler ms/image | Speedup | Paired FID/reference |
|---|---|---|---|---|
| Heun-50 | 6.056849 ± 0.032988 [6.036074, 6.094886] | 259.470 ± 1.139 [258.236, 260.481] | 1.00000 ± 0.00000 [1.00000, 1.00000] | 1.000000 ± 0.000000 [1.000000, 1.000000] |
| Euler-25 | 7.670316 ± 0.008816 [7.664025, 7.680393] | 65.169 ± 0.160 [65.075, 65.353] | 3.98153 ± 0.01864 [3.96805, 4.00280] | 1.266416 ± 0.007910 [1.257452, 1.272415] |
| AB2-25 | 6.647999 ± 0.015873 [6.630062, 6.660230] | 65.633 ± 0.420 [65.150, 65.917] | 3.95342 ± 0.01235 [3.93973, 3.96372] | 1.097618 ± 0.005580 [1.091686, 1.102763] |

[Complete audited measurements, figures, paired grids and recovery evidence](experiment-artifacts/extension-20261130-complete/README.md)
are published in a final archive. All ten generation/FID workers exited cleanly,
with healthy subsequent CUDA checks; the controller exited with return code 0.
Earlier snapshots remain unchanged. Different sample counts and noise cohorts
prevent attributing the change from the earlier 5,000-image results to count
alone. Raw FID across counts is not model improvement; the model is unchanged.

### Exploratory paired guidance checks

One balanced 2,000-image set per method and condition, seed 20361106. These
rows use their own same-CFG references and never enter the primary statistics.
Saved noise seeds and labels match exactly across CFG 1 and 5; generation
settings differ only in CFG.

| CFG | Method | Sampler ms/image | Speedup | FID | FID/reference |
|---|---|---:|---:|---:|---:|
| 1 | Heun-50 | 256.779 | 1.000x | 44.33575 | 1.00000 |
| 1 | Euler-25 | 65.059 | 3.947x | 50.19974 | 1.13226 |
| 1 | AB2-25 | 64.836 | 3.960x | 47.53667 | 1.07220 |
| 5 | Heun-50 | 273.642 | 1.000x | 20.32416 | 1.00000 |
| 5 | Euler-25 | 69.349 | 3.946x | 21.89307 | 1.07719 |
| 5 | AB2-25 | 69.902 | 3.915x | 21.03354 | 1.03490 |

AB2 meets the observed target in both single-repeat checks: ratios 1.072197188
and 1.034903405, with speedups 3.960446899x and 3.914635021x. Euler misses at
CFG 1 (ratio 1.132263275), but meets the target at CFG 5 (1.077194440).
There is no repeat SD for guidance. These limited checks do not establish
guidance-wide robustness, an optimal CFG, or a causal explanation for latency
differences between conditions. Report the absolute timings and same-condition
speedups separately.

The bounded proposal study and this predeclared extension are complete.
AB2's consistent advantage over equal-cost Euler makes the research question
reasonable, while the primary threshold miss limits the stronger quality claim.
Official large-sample evaluation, another checkpoint/model and stronger
uncertainty estimation would be further research, not completed experiments.

## Held-out evidence — 29 November 2026

The finalists were frozen on 5 November, before any final generation. Each new repeat uses 5,000 balanced images per configuration, with separate seeds 20281106 and 20291106. All generation and Inception feature extraction ran on the RTX 5080. No training took place.

| Repeat | Configuration | Passes/image | Amortized ms/image | Sampler speedup | FID | FID/reference |
|---|---|---:|---:|---:|---:|---:|
| 1 | Heun-50 | 198 | 264.492 | 1.000x | 9.149 | 1.0000 |
| 1 | Euler-25 | 50 | 66.944 | 3.951x | 10.576 | 1.1561 |
| 1 | AB2-25 | 50 | 67.040 | 3.945x | 9.631 | 1.0527 |
| 2 | Heun-50 | 198 | 255.850 | 1.000x | 9.136 | 1.0000 |
| 2 | Euler-25 | 50 | 64.941 | 3.940x | 10.654 | 1.1662 |
| 2 | AB2-25 | 50 | 64.989 | 3.937x | 9.614 | 1.0523 |

AB2-25 meets the **observed** target in both repeats: at least 2x faster sampling and FID/reference no greater than 1.10. Euler-25 misses the FID-ratio limit in both, despite similar latency. At the same 50-pass budget, AB2 has lower observed FID than Euler in each held-out repeat. This supports further investigation of velocity reuse; it is not a new-solver claim or a population-level quality guarantee.

FID mean and descriptive repeat SD: Heun-50 **9.142 ± 0.009**; Euler-25 **10.615 ± 0.055**; AB2-25 **9.622 ± 0.012**. These SDs use only two repeats and are not confidence intervals. Compare methods within each equal-count repeat; raw 5,000-image scores must not be treated as improvements over the earlier 2,000-image scores. Equal counts do not remove finite-sample FID bias; see the [metric literature note](literature.md#metric-limitations).

The 10% threshold remains a resource-limited research criterion. These evaluations do not replace a larger protocol or establish a population-level FID tolerance. The negative schedule-validation finding below remains part of the evidence.

Measured implementation: commit `141220bd9e38c0bbe4437793105bf89d62d07169`. Its source identity stayed unchanged throughout both repeats. Further controller hardening was tested in an isolated worktree and does not change the measured samplers. Both generation and FID workers exited cleanly; all post-stage CUDA probes were healthy. The historical NVIDIA shutdown failure did not recur in these final stages.

## Main screening findings

- Euler-25: 4.03x measured sampler speedup; 2,000-image FID 20.404 versus 19.223 for Heun-50 (approximately 6.1% higher). This is screening evidence, not confirmation of the 10% quality tolerance.
- AB2-25: screening FID 19.557 at 3.95x speedup. At the same 50-pass budget, it has lower observed screening FID than Euler-25.
- Neither tested nonuniform schedule improves AB2-25 validation FID. Uniform: 19.439; square-root schedule: 28.925; squared schedule: 20.651. This finding applies to these two tested schedules.

## Controlled setup

Checkpoint SHA-256: `4ebcf24698748548d13bef1b4c3b26c72c6ec2bc633002b3f558697920cb2695`. Official JiT-B/16, ImageNet-256, first EMA; RTX 5080; Python 3.14.4; PyTorch 2.14.1+cu130; bf16; batch 4; CFG 3.0 for primary evaluations (CFG 1/5 in the exploratory checks); interval (0.1,1.0); t_eps=0.05; no training, compilation or TF32. Labels, initial noise and settings are paired within each comparison. Validation and final noise ranges are disjoint.

Timing is synchronized sampler time with initial noise and labels already on GPU. It excludes model loading, RNG, transfers, warm-up, call-count checks, saving, metrics and interpreter cleanup. Per-image times below are amortized batch times, not batch-1 latency. Seven randomized rounds follow two warm-ups. Full repetitions, IQRs and peak allocated memory are in each summary.csv and timings.json.

Guided velocity evaluations, actual network forward calls per batch, and sample-equivalent passes/image are recorded separately. Here each guided evaluation performs two actual batch calls. Actual calls/batch therefore equal passes/image; total sample-equivalent work per batch is four times that count. The reference has 50 solver steps, 99 guided evaluations, 198 actual calls/batch and 198 passes/image. Heun retains its final Euler update. AB2 and nonuniform schedules are explicit additions.

## Uniform solver screen

2,000 balanced images/configuration, seed 20261106. FID uses the pinned official evaluator and ImageNet reference statistics.

| Configuration | Passes/image | Amortized ms/image | Speedup | Screening FID |
|---|---:|---:|---:|---:|
| heun_50 | 198 | 271.43 | 1.000x | 19.223 |
| euler_5 | 10 | 13.99 | 19.404x | 37.515 |
| euler_10 | 20 | 27.52 | 9.861x | 26.279 |
| euler_15 | 30 | 40.11 | 6.768x | 23.489 |
| euler_25 | 50 | 67.30 | 4.033x | 20.404 |
| euler_50 | 100 | 135.46 | 2.004x | 19.388 |
| heun_3 | 10 | 13.39 | 20.266x | 41.075 |
| heun_5 | 18 | 24.76 | 10.964x | 25.448 |
| heun_8 | 30 | 41.55 | 6.533x | 23.153 |
| heun_13 | 50 | 68.27 | 3.976x | 21.881 |
| heun_25 | 98 | 134.21 | 2.022x | 19.462 |
| ab2_5 | 10 | 13.91 | 19.520x | 30.506 |
| ab2_10 | 20 | 27.71 | 9.794x | 23.808 |
| ab2_15 | 30 | 40.97 | 6.626x | 21.726 |
| ab2_25 | 50 | 68.67 | 3.953x | 19.557 |
| ab2_50 | 100 | 139.07 | 1.952x | 19.294 |

## Schedule validation

2,000 balanced images/configuration, disjoint seed 20271106. AB2 solver and 25 steps / 50 passes are fixed.

| Configuration | Amortized ms/image | Validation FID |
|---|---:|---:|
| heun_50 | 268.65 | 19.288 |
| ab2_25 | 67.62 | 19.439 |
| ab2_25_p0_5 | 68.40 | 28.925 |
| ab2_25_p2_0 | 67.80 | 20.651 |

## Pilot agreement

64 paired images/configuration; seed 20261105. LPIPS to a generated reference measures agreement, not image quality.

| Configuration | Amortized ms/image | Paired LPIPS |
|---|---:|---:|
| heun_50 | 272.85 | 0.0000 |
| heun_25 | 136.92 | 0.1909 |
| euler_50 | 139.92 | 0.1768 |
| euler_25 | 69.77 | 0.3132 |
| ab2_50 | 138.45 | 0.0549 |
| ab2_25 | 68.78 | 0.2436 |

## Historical CUDA failure and recovered execution

After validation generation and FID had saved their complete outputs, CUDA event-handler threads remained in uninterruptible NVIDIA UVM kernel waits (`uvm_parent_gpu_replayable_faults`). Termination did not fully clear those processes. No final benchmarks were started in that state. Completed artifacts, hashes, metric results and sampler timings were preserved; cleanup incidents are recorded in cleanup-events.jsonl. The desktop also uses this GPU, so no disruptive GPU reset or reboot was attempted.

On 29 November the GPU passed tensor, pretrained-model parity, metric and shutdown qualification. A new attempt imported the frozen finalists: Heun-50, Euler-25, AB2-25. Both independent 5,000-image repeats then completed successfully. The selected configuration list and decision were saved before any final generation.

```bash
TORCH_HOME=/mnt/research/jit-sampling/torch-cache OMP_NUM_THREADS=8 \
  .venv/bin/python scripts/run_study.py \
  --checkpoint checkpoints/jit-b-16.pth \
  --selection results/study-20261105-001/selection.json \
  --output results/study-NEW
```

Reuse only complete matching stages under the same implementation/environment identity. The historical study is preserved; it must not be resumed with the changed implementation. Partial generation is never overwritten. Final sample sizes are resource-limited; report each final FID and variability rather than asserting a population-level tolerance from screening results. See the dated research log for the current attempt's status.

## Presentation assets

The [historical archive](experiment-artifacts/2026-11-05/README.md) and [new held-out archive](experiment-artifacts/2026-11-29/README.md) contain measured FID scores, all timing repetitions, summary tables, paired seeds/labels, manifests, figures and paired image grids. The new archive also includes separate untimed intermediate predictions; their final outputs matched saved benchmark images exactly. The full raw image corpus and checkpoint remain outside Git.

The [six-slide PowerPoint](jit-sampling-efficiency/presentation.pptx) was subsequently created from the proposal and completed results. It focuses on methodology, literature and hypotheses, with one slide of preliminary numbers. Its [editable content outline](jit-sampling-efficiency/presentation-outline.md) is also tracked.

The [updated six-slide copy](jit-sampling-efficiency/presentation-20261129.pptx) retains that focus, with held-out measurements on the last slide only. Its result table is native and editable; [the update source and build notes](jit-sampling-efficiency/presentation-build.md) explain how it reads measured data. The original deck is preserved.

The [extension PowerPoint](jit-sampling-efficiency/presentation-extension-20261130.pptx)
uses the completed five-stage archive. Slides 1–5 retain the question,
literature, hypotheses and methods; only slide 6 contains measured outcomes.
Its table is native and editable. All six slides were rendered from a fresh
import of the exact validated file and visually inspected; table/text values
match audited JSON. [Previews and provenance](experiment-artifacts/presentation-extension-20261130/README.md)
are published separately so the measured archive stays unchanged. The
[extension outline](jit-sampling-efficiency/presentation-outline-extension-20261130.md)
and builder are tracked. Earlier decks remain intact.

Local originals remain at `/mnt/research/jit-sampling/results/presentation-20261105-002/` and in each generation run.

Source snapshots, manifests, checkpoint/evaluator provenance, settings, labels/noise seeds and the completed-stage audit are preserved under `/mnt/research/jit-sampling/results/study-20261105-001/`.
