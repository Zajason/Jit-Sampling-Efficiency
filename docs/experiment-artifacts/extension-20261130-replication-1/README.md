# Larger-sample replication and guidance extension

Completed 1 of 5 predeclared stages. Pending: replication-2, replication-3, guidance-paired-cfg1, guidance-paired-cfg5.

The original study and presentation remain unchanged. See `docs/extension-protocol.md` for the design.

| Stage | CFG | Images/config | Method | Sampler ms/image | Speedup | FID | FID/reference | Observed target |
|---|---:|---:|---|---:|---:|---:|---:|---|
| replication-1 | 3 | 10,000 | heun_50 | 259.695 | 1.000x | 6.03959 | 1.00000 | False |
| replication-1 | 3 | 10,000 | euler_25 | 65.353 | 3.974x | 7.66653 | 1.26938 | False |
| replication-1 | 3 | 10,000 | ab2_25 | 65.917 | 3.940x | 6.66023 | 1.10276 | False |

The reference cannot meet an acceleration target relative to itself. Guidance rows are exploratory single-repeat checks.

## Primary repeat variation

- heun_50: FIDs [6.039585625658503]; mean 6.03959; sample SD not estimated from one repeat; ratios [1.0]; speedups [1.0].
- euler_25: FIDs [7.666530621492939]; mean 7.66653; sample SD not estimated from one repeat; ratios [1.269380235114565]; speedups [3.9737308062808254].
- ab2_25: FIDs [6.660230172086983]; mean 6.66023; sample SD not estimated from one repeat; ratios [1.1027627696495834]; speedups [3.939730297037964].

Sampler times are synchronized batch-4 amortized costs, excluding warm-up, loading, RNG/transfers, image saving, metrics and cleanup. GPU feature extraction and CPU FID matrix calculations are outside that boundary.

Primary repeat SD is descriptive, not a confidence interval; exploratory conditions have one repeat each.
Compare FID only within equal-count stages; counts of 2,000, 5,000 and 10,000 have different finite-sample biases. Three repeats do not establish population-level quality, another-model generalization or an optimal guidance value.

All accepted generation/metric workers exited cleanly and passed separate CUDA-health checks. Raw sample PNGs remain in the original local study; per-run receipts refer to those full original inventories. `archive.json` verifies the compact published payload independently.
