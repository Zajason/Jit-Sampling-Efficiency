# Follow-up protocol: DPM-Solver++(2M) and a cleaner schedule test

Declared on 19 December 2026, before any of these runs. It answers the two open points in the paper (`docs/paper/`):

1. There is no comparison with DPM-Solver++(2M), the standard multistep diffusion sampler.
2. The schedule test (H2) was confounded by AB2's Euler start-up step and by the guidance interval.

The frozen finalists (Heun-50, Euler-25, AB2-25), the target (≥ 2× faster, FID ≤ 1.10× the reference) and every fixed setting stay as they were: JiT-B/16, guidance 3.0 on t ∈ (0.1, 1), bf16, batch 4, 2 warm-ups, 7 timing rounds and the official FID evaluator. Nothing in these runs changes the earlier finalist selection.

## New code

All three additions are in `src/jit_pilot/samplers.py` and `src/jit_pilot/schedules.py`. Each one calls the official guided velocity `_forward_sample`, so guidance and pass counts are measured exactly as before. Euler and Heun still reproduce the official sampler bit-for-bit, and the existing parity tests still pass.

| Method | What it does | Passes |
|---|---|---|
| `dpmpp2m` | DPM-Solver++(2M) in data-prediction form on the JiT path (α = t, σ = 1 − t, λ = log(t ⁄ (1 − t))). The guided x̂ is recovered exactly from the official guided velocity. | 2N |
| `ab2h` | AB2 whose first step is a Heun step (second order), not an Euler step. | 2(N + 1) |
| `anchor` (grid option) | Moves the grid node nearest to t = 0.1 onto 0.1 exactly. The official 50-step grid also has a node there. | unchanged |

DPM-Solver++(2M) works as follows:
- The update simplifies to z ← (1 − t′)⁄(1 − t) · z + (t′ − t)⁄(1 − t) · D, with D = (1 + 1⁄2r) x̂ₙ − (1⁄2r) x̂ₙ₋₁ and r = hₙ₋₁ ⁄ hₙ in λ.
- Three steps fall back to first order (D = x̂ₙ), because λ is infinite at t = 0 and t = 1: the first step, the step after t = 0, and the final step to t = 1. The last of these is the usual "lower order final" choice.
- One difference from the official sampler: DPM-Solver++ uses the exact 1 − t, whereas the official velocity clamps 1 − t at 0.05. The two therefore integrate slightly different ODEs for t > 0.95. Report this as part of the method, not as noise.

A numerical note about the earlier schedule result. `tests/test_followup.py` checks it on a smooth test ODE.
- On the t = u^0.5 grid the first steps have size O(N^−½). That limits *any* second-order method to about order 1.5 there: Heun's error ratio on doubling N is about 2.7, not 4.
- AB2 with an Euler start-up drops to order 1 (ratio about 1.9). The Heun start-up brings it back to Heun's rate and cuts its error about 25-fold.
- So the paper's start-up explanation is correct, but p = ½ is also a hard grid for any second-order solver.

## Runs

The seeds are new and do not overlap any earlier run (earlier ranges end at 20,363,105). Every configuration other than Heun-50 in runs 1 and 3 costs exactly 50 network passes; the tests check this.

| Run | Config | Images | Seed | Configurations |
|---|---|---|---|---|
| 1 · DPM++ at the finalist budget | `configs/followup-dpmpp.json` | 10,000 | 20381106 | heun_50, euler_25, ab2_25, dpmpp2m_25 |
| 1b · DPM++ across budgets | `configs/followup-dpmpp-budgets.json` | 2,000 | 20401106 | heun_50, ab2 at 5/10/25 steps, dpmpp2m at 5/10/25/50 steps |
| 2 · Schedule test without the confounds | `configs/followup-schedule.json` | 5,000 | 20421106 | heun_50, ab2_25 and the eight grids below |

Run 2 configurations. The "Evaluations at t ≤ 0.1" column counts velocity evaluations that happen with guidance off. Heun-50 has 11 of 99.

| Configuration | Start-up | Grid | Evaluations at t ≤ 0.1 |
|---|---|---|---|
| ab2_25 (earlier finalist) | Euler | uniform | 3 of 25 |
| ab2_25_p0.5_a0.1 | Euler | u^0.5, anchored | 2 of 25 |
| ab2_25_p2_a0.1 | Euler | u^2, anchored | 9 of 25 |
| ab2h_24 | Heun | uniform | 4 of 25 |
| ab2h_24_a0.1 | Heun | uniform, anchored | 4 of 25 |
| ab2h_24_p0.5_a0.1 | Heun | u^0.5, anchored | 3 of 25 |
| ab2h_24_p0.75_a0.1 | Heun | u^0.75, anchored | 3 of 25 |
| ab2h_24_p1.5_a0.1 | Heun | u^1.5, anchored | 7 of 25 |
| ab2h_24_p2_a0.1 | Heun | u^2, anchored | 10 of 25 |

Reading run 2:
- Comparing ab2_25 with ab2_25_p\*_a0.1 isolates the anchor.
- Comparing ab2_25_p\*_a0.1 with ab2h_24_p\*_a0.1 isolates the start-up step.
- Comparing the ab2h_24 grids with each other is the cleaner test of step placement.
- Powers above 1 still spend more evaluations before guidance starts. That is a property of those grids, not a confound, so report it next to each FID.

## Analysis, fixed in advance

- Report FID, the FID ratio to the same run's Heun-50, measured speedup and the target check for every configuration.
- Run 1 is the main DPM-Solver++ result. On these seeds, **DPM-Solver++(2M) beats AB2** only if its FID is lower than AB2-25's by more than 0.1. That is about the spread of the earlier 10,000-image repeats (SDs of 0.009 to 0.033), with a margin. Otherwise call them tied.
- Run 1b is screening evidence only (2,000 images).
- For run 2, a schedule **helps** only if an ab2h grid beats ab2h_24 (uniform) by more than 0.2 FID at 5,000 images. Otherwise H2 stays unsupported. Differences in the other direction are reported the same way.
- No new finalist is chosen from runs 1b or 2 alone. Any new claim must hold in run 1 or in a later held-out repeat.

## Commands (on the GPU machine)

```bash
git pull
python -m unittest discover -s tests -v
jit-pilot --checkpoint checkpoints/jit-b-16.pth --config configs/followup-dpmpp.json --output results/followup-dpmpp-001
jit-pilot-fid --run results/followup-dpmpp-001
jit-pilot --checkpoint checkpoints/jit-b-16.pth --config configs/followup-dpmpp-budgets.json --output results/followup-dpmpp-budgets-001
jit-pilot-fid --run results/followup-dpmpp-budgets-001
jit-pilot --checkpoint checkpoints/jit-b-16.pth --config configs/followup-schedule.json --output results/followup-schedule-001
jit-pilot-fid --run results/followup-schedule-001
```

At the measured 1.34–1.40 ms per pass per image, generation takes about 80 minutes for run 1, 20 minutes for run 1b and 80 minutes for run 2. On top of that come the timing rounds and FID: about 3–3.5 hours in all. Archive each finished `results/followup-*` folder under `docs/experiment-artifacts/` the same way as the earlier runs, then push.
