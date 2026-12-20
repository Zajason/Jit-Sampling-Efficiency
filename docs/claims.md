# Claim and evidence ledger

| Claim/question | Evidence | Interpretation |
|---|---|---|
| Euler/Heun preserve the official uniform sampler | Analytic parity tests at multiple step counts; real checkpoint exact GPU parity probe at three steps | Implementation checks, not quality benchmarks |
| AB2 is second order on a smooth controlled problem | Analytic convergence tests | Does not guarantee order or quality through JiT guidance switches/clamping |
| Fewer passes can yield useful acceleration | November 5 screen and validation manifests, raw timing repetitions and FID reports | Preliminary results under the recorded GPU/batch/precision controls |
| AB2 improves on Euler at 50 passes | Screen FID 19.557 versus 20.404; the same ordering in both 5,000-image and all three 10,000-image repeats | Observed equal-cost advantage under these protocols; no population-level quality or numerical-order guarantee |
| Fixed nonuniform spacing helps | Validation FIDs 19.439 uniform, 28.925 square-root, 20.651 squared | Not supported for the two tested nonuniform AB2 schedules |
| At least 2x faster with FID within 10% in the 5,000-image protocol | AB2-25: 3.945x/3.937x speedup and FID ratios 1.0527/1.0523 in two frozen 5,000-image repeats | Observed target met in both; finite-sample results do not establish a population guarantee. Euler-25 misses the ratio limit in both |
| Does that target persist with 10,000 images? | Three extension repeats: AB2 speedups 3.93973x, 3.95681x, 3.96372x; FID/reference 1.10276277, 1.09168649, 1.09840619 | AB2 meets the observed target in two of three repeats, Euler in none. AB2 improves on equal-cost Euler each time; the chosen quality limit is not consistently met. All three primary repeats are complete. Repeat SD is descriptive |
| Does guidance change the trade-off? | Single paired 2,000-image checks: AB2 ratios 1.07219719/1.03490341 and speedups 3.96045x/3.91464x at CFG 1/5; Euler ratios 1.13226327/1.07719444 | AB2 meets the observed target in both checks; Euler misses at CFG 1 and passes at CFG 5. No repeat SD, optimal-guidance or guidance-wide robustness claim |
| Does the declared DPM++ adaptation beat AB2 at 50 passes? | New 10,000-image comparison: DPM++ FID 8.588968 versus AB2 6.640763; DPM++ ratio 1.41568172 at 3.88288x sampler speedup | The predeclared DPM++ win criterion is not met; its FID is 1.94820508 higher. The protocol tie label is not equivalence. One repeat, implementation-specific endpoint/ODE differences, no general solver ranking |
| Does DPM++ improve the budget frontier? | Separate 2,000-image screen: AB2 has lower FID at matched 10/20/50 passes. DPM++-50 has ratio 1.07783593 and speedup 1.97885130x | Not supported in this screen. Only AB2-25 meets both observed thresholds; DPM++-50 misses speed. No equal-100-pass AB2 measurement, no repeat uncertainty or new finalist |
| Do anchored AB2h schedules support H2? | Separate 5,000-image cohort: uniform AB2h FID 9.529911; anchored uniform 9.636330; powered AB2h FIDs 15.162608, 10.977630, 10.457482 and 10.844764 | Unsupported for these tested grids: none improves FID by more than 0.2; all four powers are worse by more than 0.2. Anchor-only gap is +0.10641910. One repeat, varying guidance allocations, no causal start-up claim or new finalist |
| A new numerical solver is introduced | None | Not claimed: the contribution is the controlled JiT evaluation |

Authoritative numerical records are the dated directories under
`docs/experiment-artifacts/`: the original November 5 screen, November 29
held-out runs, complete `extension-20261130-complete` archive and complete
`followup-20261220-complete` archive. The earlier
`extension-20261130-replication-1`, `extension-20261130-replication-2`,
`extension-20261130-primary-complete` and `extension-20261130-cfg1-complete`
snapshots retain their explicitly partial historical status. Each has its own
provenance. Never pool snapshots, different image counts or guidance conditions
as additional independent primary repeats.

December comparison and budget-screen snapshots also preserve their explicitly
partial historical status. Their measurements exactly match the complete
December archive; they are not extra experiments. See
[the December results report](followup-results.md) for all 22 configuration/cohort
rows and the predeclared decisions, including negative outcomes.
