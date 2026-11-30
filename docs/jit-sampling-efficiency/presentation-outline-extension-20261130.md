# Presentation outline — extension, 30 November 2026

Six slides. Original decks remain preserved. Slides 1–5 focus on the question, literature and methodology; only slide 6 reports measured outcomes.

## Slide 1

RESEARCH QUESTION

Accelerating JiT through efficient numerical sampling

Iason-Daniil Zakynthinos · ECE, NTUA · Advanced Topics in AI · 2026–2027

How much sampling time can we remove from a pretrained pixel-space transformer while retaining image quality?

JiT predicts clean images directly from noisy pixels. Generation still requires repeated transformer evaluations along an ODE trajectory.

A fixed checkpoint lets us study the sampler as the independent variable.

H1 · Reuse velocity history

A multistep solver can offer a better quality–latency trade-off than repeated Heun corrections.

H2 · Reallocate timesteps

A fixed nonuniform grid can improve quality at the same solver and evaluation budget.

Research proposal · Inference-only study: unchanged architecture and pretrained weights. Motivation: [1] Li & He, Back to Basics / JiT, arXiv:2511.13720

1/6

## Slide 2

LITERATURE AND POSITIONING

The contribution is a controlled JiT study

Work

What it establishes

What this project investigates

JiT [1]

Clean-image prediction with a transformer operating directly on pixels, without a latent tokenizer.

Keep JiT-B/16 fixed; isolate the quality cost of cheaper numerical sampling.

DPM-Solver++ [2]

Dedicated high-order guided diffusion solvers, including a multistep variant.

Test generic AB2 in JiT’s velocity formulation; do not assume the paper’s gains transfer.

Align Your Steps [3]

Schedule optimization depends on the solver, trained model and dataset.

Separate timestep placement from solver choice using a small fixed-grid ablation.

Differentiating factor: measured quality–latency frontiers for one JiT checkpoint, with realized network costs, official-sampler parity and held-out schedule selection. The contribution is empirical, rather than a new solver.

[1] Li & He, Back to Basics / JiT, arXiv:2511.13720 · [2] Lu et al., DPM-Solver++, arXiv:2211.01095 · [3] Sabour, Fidler & Kreis, Align Your Steps, ICML 2024

2/6

## Slide 3

NUMERICAL METHOD

One clean-image predictor, three integration rules

v(z,t) = [x̂(z,t) − z] / max(1 − t, ε)

JiT predicts the clean image x̂; the sampler constructs the velocity v and advances the noisy state z.

Euler

zₙ₊₁ = zₙ + hₙvₙ

One fresh velocity per step. A low-cost first-order baseline.

Heun

z* = zₙ + hₙvₙzₙ₊₁ = zₙ + ½hₙ(vₙ + v*)

A predictor and a fresh correction. Preserve the official final Euler update.

Adams–Bashforth 2

zₙ₊₁ = zₙ + ½h(3vₙ − vₙ₋₁)

Start with Euler; then reuse history with one fresh velocity. Use variable-step coefficients on nonuniform grids.

Why it is a real question: guidance switches and the denominator clamp make the dynamics nonsmooth. Higher numerical order alone does not guarantee better images.

hₙ = tₙ₊₁ − tₙ; v* is evaluated at (z*, tₙ₊₁). AB2 formula shown for uniform steps. Official velocity/steps: LTH14/JiT.

3/6


## Slide 4

EXPERIMENTAL DESIGN

Controlled study and larger-sample replication

A · Solver and grid tests: Euler, Heun and AB2 on uniform grids. Screen uniform pass budgets 10–100. Validate grids t = uᵖ, p ∈ {½, 1, 2}, at fixed AB2-25 cost.

B · Larger-sample replication: freeze Heun-50, Euler-25 and AB2-25. Three fresh 10,000-image repeats per method at CFG 3. Report each paired FID and measured speedup.

C · Guidance stress checks: compare CFG 1 and 5 with the same noise and labels. Use 2,000 images per method and condition, each with a same-CFG Heun reference. These single-repeat checks are exploratory.

Controls: JiT-B/16, ImageNet-256, first EMA; paired noise and labels; fixed guidance interval and endpoint clamp; bf16; batch 4; RTX 5080. Pinned official files stay unchanged; AB2 and nonuniform grids are additions. Freeze methods and seed blocks before evaluation.

Protocols: docs/experiment-protocol.md and docs/extension-protocol.md.

## Slide 5

EVALUATION AND INTERPRETATION

Quality, computational cost and repeatability

FID uses fixed ImageNet statistics, equal image counts and preprocessing. Paired LPIPS and grids explain agreement, not distributional quality. Synchronized sampler latency follows warm-up, with randomized rounds, median/IQR and peak allocated memory. Per-image time is amortized batch cost; exclude loading, RNG/transfers, saving and metrics.

H1: AB2 offers lower FID at matched realized cost, or comparable FID with lower latency.

H2: a validation-selected nonuniform grid improves held-out quality at the same solver and budget.

Objective: at least 2× faster, with FID ≤ 1.10× the reference. Extension repeats and paired guidance checks describe variation; SD is descriptive. Count steps, guided evaluations, actual batch calls and sample-equivalent passes separately.

## Slide 6

FOLLOW-UP EVIDENCE · PREDECLARED EXTENSION

Larger-sample replication and guidance

Three independent repeats · 10,000 balanced images per method at CFG 3

| Sampler | Passes / image | ms / image¹ | Speedup | Mean FID ± SD | FID / reference |
|---|---|---|---|---|---|
| Heun-50 reference | 198 | 259.47 | 1.00× | 6.057 ± 0.033 | 1.0000 |
| Euler-25 | 50 | 65.17 | 3.98× | 7.670 ± 0.009 | 1.2664 |
| AB2-25 | 50 | 65.63 | 3.95× | 6.648 ± 0.016 | 1.0976 |

Primary observed target: AB2 passes 2/3 at 10,000 images, 2/2 at 5,000. Euler passes 0/3 at CFG 3.

Exploratory guidance: AB2 FID/reference is 1.072 at CFG 1 and 1.035 at CFG 5; each condition uses 2,000 paired images.

Uniform grid favored in validation. Finite-sample results give no population-level quality guarantee.

¹ Mean of repeat median batch-4 sampler times, bf16, RTX 5080. FID is mean ± sample SD across three separate repeats; mean FID/reference is the mean of paired ratios. Guidance is exploratory. Timing excludes I/O and metrics.

Speaker notes keep the earlier count/cohort separate, explain that SD is not a confidence interval and cite the finite-sample FID literature. Earlier 5,000-image outcomes are not included in extension means. See ../experiment-artifacts/extension-20261130-complete/ for every per-repeat outcome.
