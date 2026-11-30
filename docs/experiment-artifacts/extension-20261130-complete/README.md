# Larger-sample replication and guidance extension

Completed 5 of 5 predeclared stages. Pending: none.

The original study and presentation remain unchanged. See `docs/extension-protocol.md` for the design.

| Stage | CFG | Images/config | Method | Sampler ms/image | Speedup | FID | FID/reference | Observed target |
|---|---:|---:|---|---:|---:|---:|---:|---|
| replication-1 | 3 | 10,000 | heun_50 | 259.695 | 1.000x | 6.03959 | 1.00000 | False |
| replication-1 | 3 | 10,000 | euler_25 | 65.353 | 3.974x | 7.66653 | 1.26938 | False |
| replication-1 | 3 | 10,000 | ab2_25 | 65.917 | 3.940x | 6.66023 | 1.10276 | False |
| replication-2 | 3 | 10,000 | heun_50 | 260.481 | 1.000x | 6.09489 | 1.00000 | False |
| replication-2 | 3 | 10,000 | euler_25 | 65.075 | 4.003x | 7.66403 | 1.25745 | False |
| replication-2 | 3 | 10,000 | ab2_25 | 65.831 | 3.957x | 6.65370 | 1.09169 | True |
| replication-3 | 3 | 10,000 | heun_50 | 258.236 | 1.000x | 6.03607 | 1.00000 | False |
| replication-3 | 3 | 10,000 | euler_25 | 65.079 | 3.968x | 7.68039 | 1.27242 | False |
| replication-3 | 3 | 10,000 | ab2_25 | 65.150 | 3.964x | 6.63006 | 1.09841 | True |
| guidance-paired-cfg1 | 1 | 2,000 | heun_50 | 256.779 | 1.000x | 44.33575 | 1.00000 | False |
| guidance-paired-cfg1 | 1 | 2,000 | euler_25 | 65.059 | 3.947x | 50.19974 | 1.13226 | False |
| guidance-paired-cfg1 | 1 | 2,000 | ab2_25 | 64.836 | 3.960x | 47.53667 | 1.07220 | True |
| guidance-paired-cfg5 | 5 | 2,000 | heun_50 | 273.642 | 1.000x | 20.32416 | 1.00000 | False |
| guidance-paired-cfg5 | 5 | 2,000 | euler_25 | 69.349 | 3.946x | 21.89307 | 1.07719 | True |
| guidance-paired-cfg5 | 5 | 2,000 | ab2_25 | 69.902 | 3.915x | 21.03354 | 1.03490 | True |

The reference cannot meet an acceleration target relative to itself. Guidance rows are exploratory single-repeat checks.

## Primary repeat variation

- heun_50: FIDs [6.039585625658503, 6.094885963575848, 6.03607447862089]; mean 6.05685; sample SD 0.03299; ratios [1.0, 1.0, 1.0]; speedups [1.0, 1.0, 1.0].
- euler_25: FIDs [7.666530621492939, 7.664025321154668, 7.680392743920777]; mean 7.67032; sample SD 0.00882; ratios [1.269380235114565, 1.2574517992553567, 1.2724151716689185]; speedups [3.9737308062808254, 4.002801462532226, 3.9680457312146875].
- ab2_25: FIDs [6.660230172086983, 6.653704637947044, 6.630061585478245]; mean 6.64800; sample SD 0.01587; ratios [1.1027627696495834, 1.0916864856390749, 1.098406192461871]; speedups [3.939730297037964, 3.9568113137216927, 3.963718599417202].

Sampler times are synchronized batch-4 amortized costs, excluding warm-up, loading, RNG/transfers, image saving, metrics and cleanup. GPU feature extraction and CPU FID matrix calculations are outside that boundary.

Primary repeat SD is descriptive, not a confidence interval; exploratory conditions have one repeat each.
Compare FID only within equal-count stages; counts of 2,000, 5,000 and 10,000 have different finite-sample biases. Three repeats do not establish population-level quality, another-model generalization or an optimal guidance value.

All accepted generation/metric workers exited cleanly and passed separate CUDA-health checks. Raw sample PNGs remain in the original local study; per-run receipts refer to those full original inventories. `archive.json` verifies the compact published payload independently.
