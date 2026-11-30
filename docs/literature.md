# Literature and experiment rationale

Primary-source check: 29 November 2026. This note explains the proposal's motivation; the three methods below are not three implemented benchmark competitors.

| Source | Relevant contribution | Relationship to this project |
|---|---|---|
| Li and He, [Back to Basics: Let Denoising Generative Models Denoise](https://arxiv.org/abs/2511.13720), 2025; revised 2026 | JiT predicts clean images using transformers directly on pixels. | Supplies the pretrained model and official sampler implementation. We hold the weights and model fixed and study inference cost. |
| Lu et al., [DPM-Solver++](https://arxiv.org/abs/2211.01095), 2022; revised 2025 | Develops high-order guided diffusion sampling with data prediction and a multistep variant; discusses stability under guidance. | Motivates evaluation reuse and stability checks. Our AB2 integrates JiT's existing velocity with standard variable-step coefficients. It is not an implementation or reproduction of DPM-Solver++. |
| Sabour, Fidler and Kreis, [Align Your Steps](https://proceedings.mlr.press/v235/sabour24a.html), ICML 2024 | Optimizes sampling schedules for particular models, solvers and datasets. | Motivates isolating timestep placement. We test a small predeclared power-grid family with held-out validation; we do not implement the paper's schedule optimizer. |

The project contribution is an empirical JiT quality–latency comparison using actual network-pass accounting, controlled paired inputs, measured CUDA latency, separate schedule validation and frozen final repeats. It introduces neither a new generative model nor a new numerical solver. Direct performance comparisons with these papers would require matching models, datasets, evaluation protocols and implementations, which this study does not do.

## Hypotheses tied to code and evidence

H1: velocity reuse in AB2 may improve the measured quality–latency trade-off relative to the official Heun reference. Compare Euler, Heun and AB2 at recorded realized pass budgets and report both latency and FID. The equal-50-pass Euler/AB2 comparison helps distinguish velocity reuse from simply taking fewer steps.

H2: timestep placement may improve quality at a fixed solver and budget. Hold AB2 and 25 steps fixed, evaluate the predeclared powers 0.5, 1 and 2 only on validation seeds, then freeze the winner before final generation. The historical validation favored uniform spacing; that negative result is part of the study.

Our implementation-specific caution is that classifier-free guidance switches and the denominator clamp can make JiT's sampled field nonsmooth. Smooth-ODE AB2 convergence tests therefore establish an implementation property, not a theorem about image quality in this setting. This is a reason to measure stability and generated-image quality directly, not a claim established by the cited abstracts.

The target is at least 2x measured sampler acceleration with observed FID/reference at most 1.10 under an equal-count protocol. Two 5,000-image repeats provide descriptive evidence within the semester compute budget; they do not provide a population-level guarantee or match the official large-sample evaluation protocol.

## Metric limitations

Chong and Forsyth, [Effectively Unbiased FID and Inception Score and where to find them](https://arxiv.org/abs/1911.07023), CVPR 2020, show that finite-sample FID has model-dependent bias. Equal sample counts alone do not remove that bias. This project uses equal counts to control its comparisons, but does not implement their infinite-sample extrapolation or claim an unbiased FID estimate.

Consequently, compare the three finalists within each 5,000-image repeat. Do not interpret a lower raw score relative to the earlier 2,000-image screen as an improvement in the unchanged model. Report both held-out estimates, their paired reference ratios and descriptive repeat variation. Population-level quality claims would require a stronger evaluation design; that is a limitation of this resource-limited semester study.

## Larger-sample follow-up

The separately predeclared extension adds three independent 10,000-image
repeats of the frozen finalists at CFG 3, plus paired single-repeat 2,000-image
guidance checks at CFG 1 and 5. Three-repeat SD and ranges describe sampling
variation; they do not remove the model-dependent FID bias discussed above or
constitute confidence intervals. Keep each guidance condition separate from
the primary repeat statistics.

The three primary repeats show AB2 below equal-cost Euler in observed FID,
with approximately 3.95x sampler acceleration versus Heun. AB2 meets the chosen
combined target in two of three repeats; its quality ratios straddle the 1.10
limit. This makes the question worth investigating while qualifying a broad
claim that the target is consistently met. The earlier two 5,000-image repeats
and this extension differ in both count and noise cohort, so they do not
isolate a causal effect of sample count. See experiment-results.md for all
per-repeat values and the archived measurements.
