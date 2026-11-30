# JiT pilot results

Samples per configuration: 2000; timing batch size: 4.

| Sampler | Passes/image | Batch ms | Amortized ms/image | Speedup | Paired pixel RMSE |
|---|---:|---:|---:|---:|---:|
| heun_50 | 198 | 1094.57 | 273.64 | 1.00x | 0.0000 |
| euler_25 | 50 | 277.40 | 69.35 | 3.95x | 0.1259 |
| ab2_25 | 50 | 279.61 | 69.90 | 3.91x | 0.1086 |

Timing excludes initial-noise creation and transfer, model loading, file saving and metrics.
Per-image time is amortized batch cost, not single-image latency unless batch size is 1.
Paired distances measure agreement with Heun-50, not image quality. No FID has been computed by this command.
Inspect paired_grid.png before selecting candidates for the separate 2000-image FID screen.
