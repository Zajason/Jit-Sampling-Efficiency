# Measured JiT experiment results

Actual pretrained JiT outputs; no training.

Synchronized sampler timing excludes loading, RNG/transfers, warm-up, instrumentation, saving, metrics and cleanup. Per-image latency is amortized batch time. Paired distances measure agreement, not image quality.

- heun_50: FIDs [9.14866807882936, 9.135646682972947] (SD 0.009); speedups [1.0, 1.0]; FID/reference ratios [1.0, 1.0]; observed target met [False, False].
- euler_25: FIDs [10.576368009298221, 10.654189732501095] (SD 0.055); speedups [3.950963618220928, 3.93972137456218]; FID/reference ratios [1.1560554955286504, 1.1662217358250526]; observed target met [False, False].
- ab2_25: FIDs [9.630883916155597, 9.613747988034447] (SD 0.012); speedups [3.945280479414374, 3.9368170412729686]; FID/reference ratios [1.052708856980189, 1.0523336028255763]; observed target met [True, True].

Finite-sample FID and descriptive variation do not establish a population-level 10% quality guarantee. Screening and validation use separate seeds; final selection is frozen before final generation.

Validation fixed solver ab2_25: uniform FID 19.439; lowest observed FID 19.439 (ab2_25).
