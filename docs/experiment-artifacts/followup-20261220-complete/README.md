# December follow-up evidence

Accepted 3/3 stages. Pending: none.

| Stage | Configuration | Images | ms/image | Speedup | FID | FID/reference | Target | Evaluations ≤ guidance start |
|---|---|---:|---:|---:|---:|---:|---|---:|
| comparison | heun_50 | 10000 | 283.154 | 1.000x | 6.06702 | 1.00000 | False | 11/99 |
| comparison | euler_25 | 10000 | 71.401 | 3.966x | 7.70460 | 1.26992 | False | 3/25 |
| comparison | ab2_25 | 10000 | 70.699 | 4.005x | 6.64076 | 1.09457 | True | 3/25 |
| comparison | dpmpp2m_25 | 10000 | 72.924 | 3.883x | 8.58897 | 1.41568 | False | 3/25 |
| budget-screen | heun_50 | 2000 | 273.035 | 1.000x | 19.32996 | 1.00000 | False | 11/99 |
| budget-screen | ab2_5 | 2000 | 13.727 | 19.891x | 30.52456 | 1.57913 | False | 1/5 |
| budget-screen | ab2_10 | 2000 | 27.248 | 10.020x | 23.39647 | 1.21037 | False | 2/10 |
| budget-screen | ab2_25 | 2000 | 68.816 | 3.968x | 19.65954 | 1.01705 | True | 3/25 |
| budget-screen | dpmpp2m_5 | 2000 | 13.940 | 19.587x | 33.75991 | 1.74651 | False | 1/5 |
| budget-screen | dpmpp2m_10 | 2000 | 27.800 | 9.821x | 24.46549 | 1.26568 | False | 2/10 |
| budget-screen | dpmpp2m_25 | 2000 | 68.691 | 3.975x | 21.32415 | 1.10317 | False | 3/25 |
| budget-screen | dpmpp2m_50 | 2000 | 137.977 | 1.979x | 20.83452 | 1.07784 | False | 6/50 |
| schedule-validation | heun_50 | 5000 | 278.606 | 1.000x | 9.09717 | 1.00000 | False | 11/99 |
| schedule-validation | ab2_25 | 5000 | 71.189 | 3.914x | 9.69065 | 1.06524 | True | 3/25 |
| schedule-validation | ab2_25_p0.5_a0.1 | 5000 | 70.349 | 3.960x | 15.80495 | 1.73735 | False | 2/25 |
| schedule-validation | ab2_25_p2_a0.1 | 5000 | 69.517 | 4.008x | 10.72967 | 1.17945 | False | 9/25 |
| schedule-validation | ab2h_24 | 5000 | 70.885 | 3.930x | 9.52991 | 1.04757 | True | 4/25 |
| schedule-validation | ab2h_24_a0.1 | 5000 | 70.377 | 3.959x | 9.63633 | 1.05927 | True | 4/25 |
| schedule-validation | ab2h_24_p0.5_a0.1 | 5000 | 71.050 | 3.921x | 15.16261 | 1.66674 | False | 3/25 |
| schedule-validation | ab2h_24_p0.75_a0.1 | 5000 | 70.792 | 3.936x | 10.97763 | 1.20671 | False | 3/25 |
| schedule-validation | ab2h_24_p1.5_a0.1 | 5000 | 70.819 | 3.934x | 10.45748 | 1.14953 | False | 7/25 |
| schedule-validation | ab2h_24_p2_a0.1 | 5000 | 71.294 | 3.908x | 10.84476 | 1.19210 | False | 10/25 |

## Fixed decision rules

```json
{
  "dpmpp_vs_ab2": {
    "ab2_minus_dpmpp_fid": -1.9482050758938954,
    "margin": 0.1,
    "dpmpp_beats_ab2": false,
    "declared_label": "tied-by-protocol-rule",
    "ab2_lower_by_more_than_margin": true,
    "warning": "The protocol tie label is not a statistical equivalence test; report the signed difference."
  },
  "schedules": [
    {
      "configuration": "ab2h_24_a0.1",
      "uniform_minus_grid_fid": -0.10641909668464677,
      "margin": 0.2,
      "outcome": "tied-within-margin"
    },
    {
      "configuration": "ab2h_24_p0.5_a0.1",
      "uniform_minus_grid_fid": -5.632697794151227,
      "margin": 0.2,
      "outcome": "worse"
    },
    {
      "configuration": "ab2h_24_p0.75_a0.1",
      "uniform_minus_grid_fid": -1.4477199568519836,
      "margin": 0.2,
      "outcome": "worse"
    },
    {
      "configuration": "ab2h_24_p1.5_a0.1",
      "uniform_minus_grid_fid": -0.9275711918585898,
      "margin": 0.2,
      "outcome": "worse"
    },
    {
      "configuration": "ab2h_24_p2_a0.1",
      "uniform_minus_grid_fid": -1.3148535740481293,
      "margin": 0.2,
      "outcome": "worse"
    }
  ]
}
```

Each stage has one noise repeat. No repeat SD or confidence interval; unequal-count stages are not pooled. No new finalist selection.

Each stage has its own paired Heun reference. Primary comparison uses 10,000 images; budget screening uses 2,000; schedule validation uses 5,000. Do not compare raw FIDs across unequal counts.
The one-sided protocol tie label is not proof of equivalence; the signed FID difference is retained. The reference cannot meet an acceleration target relative to itself.
Sampler time is synchronized, amortized batch-4 time after warm-up; excludes loading, RNG/transfers, hooks, saving, metrics and shutdown. It includes production grid construction and DPM coefficient setup. FID GPU feature extraction and CPU covariance math are outside timing.
Grid/evaluation profiles come from untimed real-checkpoint CUDA qualification, not analytic substitutes. AB2h comparisons hold cost fixed while changing interval count. Powered anchored grids also change the power. Anchoring does not remove all guidance effects.
DPM++ is the declared JiT-path data-prediction adaptation, with endpoint first-order fallbacks and an unclamped denominator; it is not official-JiT parity. Official Euler/Heun files are unchanged.
All accepted generation/FID workers exited cleanly and passed separate post-exit CUDA checks. Full raw PNGs and checkpoint remain on the research disk. Compact selected grids and receipts are published here.
