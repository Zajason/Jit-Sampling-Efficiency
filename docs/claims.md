# Claim and evidence ledger

| Claim/question | Evidence | Interpretation |
|---|---|---|
| Euler/Heun preserve the official uniform sampler | Analytic parity tests at multiple step counts; real checkpoint exact GPU parity probe at three steps | Implementation checks, not quality benchmarks |
| AB2 is second order on a smooth controlled problem | Analytic convergence tests | Does not guarantee order or quality through JiT guidance switches/clamping |
| Fewer passes can yield useful acceleration | November 5 screen and validation manifests, raw timing repetitions and FID reports | Preliminary results under the recorded GPU/batch/precision controls |
| AB2 improves on Euler at 50 passes | Screen FID 19.557 versus 20.404 on 2,000 images | Observed screen comparison; held-out repeats remain necessary |
| Fixed nonuniform spacing helps | Validation FIDs 19.439 uniform, 28.925 square-root, 20.651 squared | Not supported for the two tested nonuniform AB2 schedules |
| At least 2x faster with FID within 10% of Heun-50 | AB2-25: 3.945x/3.937x speedup and FID ratios 1.0527/1.0523 in two frozen 5,000-image repeats | Observed target met in both; finite-sample results do not establish a population guarantee. Euler-25 misses the ratio limit in both |
| A new numerical solver is introduced | None | Not claimed: the contribution is the controlled JiT evaluation |

Authoritative numerical records: `docs/experiment-artifacts/2026-11-05/`. Each later dated archive must retain its own provenance; never pool screen and final measurements as independent final repeats.
