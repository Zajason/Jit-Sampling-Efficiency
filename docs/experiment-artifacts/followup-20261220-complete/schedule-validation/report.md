# JiT pilot results

Samples per configuration: 5000; timing batch size: 4.

| Sampler | Passes/image | Batch ms | Amortized ms/image | Speedup | Paired pixel RMSE |
|---|---:|---:|---:|---:|---:|
| heun_50 | 198 | 1114.42 | 278.61 | 1.00x | 0.0000 |
| ab2_25 | 50 | 284.75 | 71.19 | 3.91x | 0.0893 |
| ab2_25_p0.5_a0.1 | 50 | 281.40 | 70.35 | 3.96x | 0.1395 |
| ab2_25_p2_a0.1 | 50 | 278.07 | 69.52 | 4.01x | 0.0808 |
| ab2h_24 | 50 | 283.54 | 70.89 | 3.93x | 0.0588 |
| ab2h_24_a0.1 | 50 | 281.51 | 70.38 | 3.96x | 0.0590 |
| ab2h_24_p0.5_a0.1 | 50 | 284.20 | 71.05 | 3.92x | 0.1154 |
| ab2h_24_p0.75_a0.1 | 50 | 283.17 | 70.79 | 3.94x | 0.1307 |
| ab2h_24_p1.5_a0.1 | 50 | 283.28 | 70.82 | 3.93x | 0.0844 |
| ab2h_24_p2_a0.1 | 50 | 285.18 | 71.29 | 3.91x | 0.0824 |

Timing excludes initial-noise creation and transfer, model loading, file saving and metrics.
Per-image time is amortized batch cost, not single-image latency unless batch size is 1.
Paired distances measure agreement with Heun-50, not image quality. No FID has been computed by this command.
Inspect paired_grid.png before selecting candidates for the separate 2000-image FID screen.
