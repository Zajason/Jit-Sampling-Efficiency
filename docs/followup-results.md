# December follow-up results — in progress

Updated 20 December 2026. The main 10,000-image comparison is accepted; the
2,000-image budget screen and 5,000-image schedule study remain pending.
The [original protocol](followup-protocol.md) and its three configs remain
unchanged. [Execution review](followup-execution-notes.md) records limits of
the proposed ablations and the pre-run test evidence.

## Main paired comparison

10,000 balanced images/configuration, seed 20381106, JiT-B/16 first EMA,
bf16, batch 4, CFG 3 on (0.1,1), uniform grids, fixed checkpoint and evaluator.
Each candidate costs 50 passes/image; Heun-50 uses 198. No training occurred.

| Method | Sampler ms/image | Speedup | FID | FID/reference | Observed combined target |
|---|---:|---:|---:|---:|---|
| heun_50 | 283.154 | 1.0000x | 6.067019 | 1.00000000 | Reference |
| euler_25 | 71.401 | 3.9657x | 7.704600 | 1.26991531 | Miss |
| ab2_25 | 70.699 | 4.0051x | 6.640763 | 1.09456767 | Meet |
| dpmpp2m_25 | 72.924 | 3.8829x | 8.588968 | 1.41568172 | Miss |

DPM++ does not meet the predeclared win rule. Its observed FID is
**1.948205076 higher than AB2**, with slightly higher measured sampler latency
at the same pass budget. It also exceeds the 1.10 quality-ratio limit versus
Heun. AB2 meets the observed combined target in this repeat; Euler misses.
This is evidence for this JiT-path implementation and cohort, not a general
ranking of the solver families. Do not tune a replacement on these outcomes.

The protocol uses a one-sided DPM++ win rule and otherwise calls the pair
tied. The archive retains that declared label, but **it is not evidence of
equivalence**. The signed difference is −1.948205076 for AB2 minus DPM++, and
an explicit adverse-direction flag records that AB2 has lower FID by more
than the 0.1 margin. Report the actual gap instead of presenting the methods
as numerically equal.

DPM++ here is the declared data-prediction JiT-path adaptation. It uses
first-order endpoint fallbacks and an unclamped denominator, whereas the
official velocity clamps it at 0.05. These method differences are not noise;
no causal explanation of the observed quality gap has been established.

Sampler times are medians of seven randomized batch-4 rounds after two
warm-ups, amortized per image. They exclude loading, input RNG/transfers,
hooks, saving, metrics and shutdown, and include production grid/coefficient
setup. This one noise repeat gives no repeat SD or confidence interval.
It is not pooled with earlier November cohorts or different sample counts.

[Audited measurements, all timing repetitions, paired grid and provenance](experiment-artifacts/followup-20261220-comparison/README.md).
Both generation/FID workers exited cleanly and passed separate post-exit
CUDA-health checks in matching source-aware environments. Execution stayed
at clean frozen source `966ced75e3812456bd5cf45b7f765c50e97ae2a8`.
Full PNGs remain on the research disk; compact evidence is published in Git.

## Pending stages

- Budget screen: 2,000 images for each of eight configurations. Screening only.
- Schedule validation: 5,000 images for each of ten configurations. The fixed
  comparison is against uniform AB2h-24, with a strict 0.2 FID margin.
  Actual CUDA grid nodes and guidance evaluation counts are preserved in
  the qualification report. Anchoring and fixed-cost start-up changes do not
  constitute pure one-variable ablations.

No new finalist is selected from these screens. All predeclared outcomes,
including this negative DPM++ result, remain part of the evidence.
