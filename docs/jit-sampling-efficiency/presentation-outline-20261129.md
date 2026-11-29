# Presentation outline — 29 November 2026

Six slides. The original deck is preserved; this copy uses both held-out repeats and keeps measured numbers on the last slide.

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

Separate solver choice from timestep placement

A · Solver comparison

Euler, Heun and AB2 on uniform grids.

Nominal budgets: 10, 20, 30, 50 and 100 sample-equivalent passes per image. Report the nearest feasible realized count.

B · Schedule ablation

Hold the solver and pass budget fixed.

Compare t = uᵖ with p ∈ {½, 1, 2}. Select on separate validation noise; freeze the grid before final evaluation.

C · Held-out evaluation

Compare frozen finalists with the official Heun reference.

Use larger, equal-sized image sets and independent seed ranges. Report repeatability and the quality–latency frontier.

Controls shared across every comparison

JiT-B/16, ImageNet-256, first EMA · same paired noise and labels · CFG 3.0 · fixed guidance interval and endpoint clamp · bf16 · batch 4 · RTX 5080

Pinned official files stay unchanged. Euler/Heun parity is checked analytically and with pretrained GPU execution; AB2 and nonuniform grids are additions.

Protocol: configs/solver-budgets.json and docs/experiment-protocol.md. Separate and disjoint noise ranges prevent tuning on final evaluation seeds.

4/6

## Slide 5

EVALUATION AND INTERPRETATION

Test the trade-off, not just the step count

Evidence needed

Distributional quality

FID against fixed ImageNet statistics; equal image counts and preprocessing. Paired LPIPS and grids explain agreement, not distributional quality.

Measured computational cost

Synchronized sampler latency after warm-up; randomized repeated rounds, median/IQR and peak allocated memory.

Timing excludes loading, noise creation/transfers, image saving and metrics. Per-image time is amortized batch cost.

What would support the hypotheses?

H1: AB2 offers lower FID at matched realized cost, or comparable FID with lower latency.

H2: a validation-selected nonuniform grid improves held-out quality at the same solver and budget.

Objective: at least 2× faster, with FID ≤ 1.10× the reference.

A target to test. Negative results still map useful operating points and the limits of reuse.

Count solver steps, guided velocity evaluations, actual batch forward calls and sample-equivalent passes separately. Fewer passes alone are not measured speedup.

5/6

## Slide 6

PRELIMINARY EVIDENCE · HELD-OUT REPEATS

Preliminary held-out evidence

Two independent seeds · 5,000 balanced images per configuration and repeat

| Sampler | Passes / image | ms / image¹ | Speedup | FID run 1 ↓ | FID run 2 ↓ |
|---|---|---|---|---|---|
| Heun-50 reference | 198 | 260.17 | 1.00× | 9.149 | 9.136 |
| Euler-25 | 50 | 65.94 | 3.95× | 10.576 | 10.654 |
| AB2-25 | 50 | 66.01 | 3.94× | 9.631 | 9.614 |

Encouraging for H1

AB2 meets the observed target in both repeats at about 4× speedup. Euler does not.

No support yet for H2

Neither tested nonuniform grid beat uniform AB2 on separate validation seeds.

Finite-sample FID supports further study; it does not establish a population-level quality guarantee.

¹ Mean of repeat median batch-4 sampler times; bf16, RTX 5080; excludes I/O and metrics. FIDs shown per repeat. Held-out: 29 Nov 2026; validation: 5 Nov 2026.

6/6
