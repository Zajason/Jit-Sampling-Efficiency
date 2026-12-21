# December follow-up results — complete

Updated 20 December 2026. All three GPU stages are complete: 40,000 main
comparison outputs, 16,000 budget-screen outputs and 50,000 schedule outputs.
All 106,000 images passed dataset/FID audits; all six generation/FID workers
exited cleanly with matching environments and healthy post-exit CUDA checks.
[Complete audited evidence](experiment-artifacts/followup-20261220-complete/README.md)
retains all 22 configuration/cohort measurements and their provenance.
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

## Budget screen

2,000 balanced images/configuration, seed 20401106, with the same fixed
model, guidance, batch and precision. This is a separate small-sample screen;
compare within its cohort, not its raw FIDs against the 10,000-image study.

| Method | Passes/image | Sampler ms/image | Speedup | FID | FID/reference | Observed combined target |
|---|---:|---:|---:|---:|---:|---|
| heun_50 | 198 | 273.035 | 1.0000x | 19.329955 | 1.00000000 | Reference |
| ab2_5 | 10 | 13.727 | 19.8911x | 30.524564 | 1.57913264 | Miss |
| ab2_10 | 20 | 27.248 | 10.0205x | 23.396467 | 1.21037356 | Miss |
| ab2_25 | 50 | 68.816 | 3.9676x | 19.659543 | 1.01705060 | Meet |
| dpmpp2m_5 | 10 | 13.940 | 19.5866x | 33.759911 | 1.74650742 | Miss |
| dpmpp2m_10 | 20 | 27.800 | 9.8213x | 24.465485 | 1.26567727 | Miss |
| dpmpp2m_25 | 50 | 68.691 | 3.9748x | 21.324149 | 1.10316598 | Miss |
| dpmpp2m_50 | 100 | 137.977 | 1.9789x | 20.834521 | 1.07783593 | Miss |

AB2 has lower observed FID than DPM++ at the matched 10-, 20- and 50-pass
budgets. Only AB2-25 meets both observed thresholds in this screen. The
100-pass DPM++-50 reaches a 1.07783593 quality ratio but only 1.97885130x
speedup, below the strict 2x target. DPM++-25 narrowly misses the 1.10 quality
ratio at 1.10316598. Evaluate thresholds before rounding. No AB2-50 was
measured here; do not infer an equal-100-pass comparison.

[Two-stage audited evidence](experiment-artifacts/followup-20261220-budget-screen/README.md)
contains all eight screen outcomes, raw timings, worker receipts and the
unchanged main measurements. All 16,000 images passed audit; both workers
exited cleanly with matching environments and healthy post-exit CUDA checks.

## Schedule study

5,000 balanced images/configuration, seed 20421106. Heun-50 uses 198 passes
per image; every candidate uses 50. AB2h-24 has 24 intervals and a Heun
first step, giving 25 guided velocity evaluations and 50 actual calls/batch.
The guidance column counts evaluations at or below 0.1 in the actual CUDA
grid; those evaluations have guidance off.

| Method | Sampler ms/image | Speedup | FID | FID/reference | Guidance off / evaluations | Observed combined target |
|---|---:|---:|---:|---:|---:|---|
| heun_50 | 278.606 | 1.0000x | 9.097174 | 1.00000000 | 11/99 | Reference |
| ab2_25 | 71.189 | 3.9136x | 9.690646 | 1.06523702 | 3/25 | Meet |
| ab2_25_p0.5_a0.1 | 70.349 | 3.9603x | 15.804952 | 1.73734748 | 2/25 | Miss |
| ab2_25_p2_a0.1 | 69.517 | 4.0078x | 10.729673 | 1.17945122 | 9/25 | Miss |
| ab2h_24 | 70.885 | 3.9304x | 9.529911 | 1.04756829 | 4/25 | Meet |
| ab2h_24_a0.1 | 70.377 | 3.9588x | 9.636330 | 1.05926632 | 4/25 | Meet |
| ab2h_24_p0.5_a0.1 | 71.050 | 3.9213x | 15.162608 | 1.66673838 | 3/25 | Miss |
| ab2h_24_p0.75_a0.1 | 70.792 | 3.9356x | 10.977630 | 1.20670782 | 3/25 | Miss |
| ab2h_24_p1.5_a0.1 | 70.819 | 3.9340x | 10.457482 | 1.14953085 | 7/25 | Miss |
| ab2h_24_p2_a0.1 | 71.294 | 3.9078x | 10.844764 | 1.19210258 | 10/25 | Miss |

No tested AB2h grid meets the predeclared schedule-help criterion of more
than 0.2 lower FID than uniform `ab2h_24`. H2 remains unsupported for these
tested grids and settings. The signed contrasts below use uniform minus
candidate FID: positive would favor the candidate.

| AB2h candidate | Uniform minus candidate FID | Predeclared outcome |
|---|---:|---|
| ab2h_24_a0.1 | -0.106419097 | Within the 0.2 margin |
| ab2h_24_p0.5_a0.1 | -5.632697794 | Worse by more than 0.2 |
| ab2h_24_p0.75_a0.1 | -1.447719957 | Worse by more than 0.2 |
| ab2h_24_p1.5_a0.1 | -0.927571192 | Worse by more than 0.2 |
| ab2h_24_p2_a0.1 | -1.314853574 | Worse by more than 0.2 |

Uniform AB2, uniform AB2h and anchored uniform AB2h meet the observed
combined speed/quality target in this cohort. None of the powered grids
does. A within-margin label is an operational rule, not statistical equivalence.

### Descriptive contrasts specified before schedule outcomes

Anchoring alone raises uniform AB2h FID by 0.106419097 in this cohort.
Against that anchored uniform baseline, each powered, anchored AB2h grid
also has higher FID; this keeps the anchor fixed when describing power:

| AB2h power | Powered minus anchored-uniform FID |
|---|---:|
| 0.5 | 5.526278697 |
| 0.75 | 1.341300860 |
| 1.5 | 0.821152095 |
| 2 | 1.208434477 |

The fixed-cost uniform AB2h comparison has 0.160735564 lower FID than AB2-25.
This changes both start-up and interval count, so it does not isolate a
start-up effect. At power 0.5 the AB2h variant also has lower FID than its
AB2 counterpart, yet both remain far above their uniform variants. The
smooth analytic test does not establish a causal explanation for image FID.

Actual guidance-off counts vary from 2 to 10 among the 25-evaluation
candidates despite anchoring. These allocations remain part of the methods.
This single cohort supplies no repeat SD, confidence interval or general
claim about nonuniform grids. No new finalist is selected and no method is
retuned on these data.

## Completion and evidence

Execution ran from 13:44:47 to 17:29:36 UTC on 20 December 2026, using the
qualified RTX 5080. Total supervised wall time was 13,489.115176 seconds
(3 h 44 min 49 s), including qualification, saving, metrics and audits. It is
not sampler latency. The sampler timing boundaries stated above apply to
all three stages.

The complete archive contains 99 SHA-verified payloads plus its receipt.
Its earlier-stage measurements and decisions exactly match both historical
partial snapshots. All earlier evidence snapshots remain intact, and all
eight pinned official-source/statistics hashes still match. The frozen
execution checkout remains clean at `966ced7`.

All 86 tests passed before generation, including opt-in pretrained GPU
checks. The final evidence figure and paired grids were visually inspected.
Full raw PNGs stay on the research disk; GitHub contains measured tables,
all timing repetitions, selected paired grids, manifests and worker/health
receipts. Cumulative snapshots are not additional independent repeats.

The original protocol/configs and experiment archives remain unchanged. On
21 December 2026, the paper, poster and both current presentation decks were
updated from this evidence. [Current deliverables and build notes](deliverables-build.md)
identify the outputs and their validation scope.
