# JiT pilot results

Samples per configuration: 10000; timing batch size: 4.

| Sampler | Passes/image | Batch ms | Amortized ms/image | Speedup | Paired pixel RMSE |
|---|---:|---:|---:|---:|---:|
| heun_50 | 198 | 1132.62 | 283.15 | 1.00x | 0.0000 |
| euler_25 | 50 | 285.60 | 71.40 | 3.97x | 0.1100 |
| ab2_25 | 50 | 282.80 | 70.70 | 4.01x | 0.0894 |
| dpmpp2m_25 | 50 | 291.70 | 72.92 | 3.88x | 0.1070 |

Timing excludes initial-noise creation and transfer, model loading, file saving and metrics.
Per-image time is amortized batch cost, not single-image latency unless batch size is 1.
Paired distances measure agreement with Heun-50, not image quality. No FID has been computed by this command.
Inspect paired_grid.png before selecting candidates for the separate 2000-image FID screen.
