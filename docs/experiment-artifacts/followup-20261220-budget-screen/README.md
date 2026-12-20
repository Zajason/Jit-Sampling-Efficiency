# December follow-up evidence

Accepted 2/3 stages. Pending: schedule-validation.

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
  }
}
```

Each stage has one noise repeat. No repeat SD or confidence interval; unequal-count stages are not pooled. No new finalist selection.

Each stage has its own paired Heun reference. Primary comparison uses 10,000 images; budget screening uses 2,000; schedule validation uses 5,000. Do not compare raw FIDs across unequal counts.
The one-sided protocol tie label is not proof of equivalence; the signed FID difference is retained. The reference cannot meet an acceleration target relative to itself.
Sampler time is synchronized, amortized batch-4 time after warm-up; excludes loading, RNG/transfers, hooks, saving, metrics and shutdown. It includes production grid construction and DPM coefficient setup. FID GPU feature extraction and CPU covariance math are outside timing.
Grid/evaluation profiles come from untimed real-checkpoint CUDA qualification, not analytic substitutes. AB2h comparisons hold cost fixed while changing interval count. Powered anchored grids also change the power. Anchoring does not remove all guidance effects.
DPM++ is the declared JiT-path data-prediction adaptation, with endpoint first-order fallbacks and an unclamped denominator; it is not official-JiT parity. Official Euler/Heun files are unchanged.
All accepted generation/FID workers exited cleanly and passed separate post-exit CUDA checks. Full raw PNGs and checkpoint remain on the research disk. Compact selected grids and receipts are published here.
