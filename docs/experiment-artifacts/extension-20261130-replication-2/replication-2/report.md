# JiT pilot results

Samples per configuration: 10000; timing batch size: 4.

| Sampler | Passes/image | Batch ms | Amortized ms/image | Speedup | Paired pixel RMSE |
|---|---:|---:|---:|---:|---:|
| heun_50 | 198 | 1041.92 | 260.48 | 1.00x | 0.0000 |
| euler_25 | 50 | 260.30 | 65.07 | 4.00x | 0.1105 |
| ab2_25 | 50 | 263.32 | 65.83 | 3.96x | 0.0903 |

Timing excludes initial-noise creation and transfer, model loading, file saving and metrics.
Per-image time is amortized batch cost, not single-image latency unless batch size is 1.
Paired distances measure agreement with Heun-50, not image quality. No FID has been computed by this command.
Inspect paired_grid.png before selecting candidates for the separate 2000-image FID screen.
