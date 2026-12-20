# JiT pilot results

Samples per configuration: 2000; timing batch size: 4.

| Sampler | Passes/image | Batch ms | Amortized ms/image | Speedup | Paired pixel RMSE |
|---|---:|---:|---:|---:|---:|
| heun_50 | 198 | 1092.14 | 273.04 | 1.00x | 0.0000 |
| ab2_5 | 10 | 54.91 | 13.73 | 19.89x | 0.1710 |
| ab2_10 | 20 | 108.99 | 27.25 | 10.02x | 0.1445 |
| ab2_25 | 50 | 275.27 | 68.82 | 3.97x | 0.0895 |
| dpmpp2m_5 | 10 | 55.76 | 13.94 | 19.59x | 0.1777 |
| dpmpp2m_10 | 20 | 111.20 | 27.80 | 9.82x | 0.1547 |
| dpmpp2m_25 | 50 | 274.76 | 68.69 | 3.97x | 0.1069 |
| dpmpp2m_50 | 100 | 551.91 | 137.98 | 1.98x | 0.0609 |

Timing excludes initial-noise creation and transfer, model loading, file saving and metrics.
Per-image time is amortized batch cost, not single-image latency unless batch size is 1.
Paired distances measure agreement with Heun-50, not image quality. No FID has been computed by this command.
Inspect paired_grid.png before selecting candidates for the separate 2000-image FID screen.
