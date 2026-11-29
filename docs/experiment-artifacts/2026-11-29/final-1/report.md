# JiT pilot results

Samples per configuration: 5000; timing batch size: 4.

| Sampler | Passes/image | Batch ms | Amortized ms/image | Speedup | Paired pixel RMSE |
|---|---:|---:|---:|---:|---:|
| heun_50 | 198 | 1057.97 | 264.49 | 1.00x | 0.0000 |
| euler_25 | 50 | 267.77 | 66.94 | 3.95x | 0.1105 |
| ab2_25 | 50 | 268.16 | 67.04 | 3.95x | 0.0903 |

Timing excludes initial-noise creation and transfer, model loading, file saving and metrics.
Per-image time is amortized batch cost, not single-image latency unless batch size is 1.
Paired distances measure agreement with Heun-50, not image quality. No FID has been computed by this command.
Inspect paired_grid.png before selecting candidates for the separate 2000-image FID screen.
