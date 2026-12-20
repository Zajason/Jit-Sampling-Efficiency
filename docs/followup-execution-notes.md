# Follow-up execution notes — 20 December 2026

Pulled `2275830` from GitHub after the user's request to follow the new
guidance. The original protocol and all three config files remain unchanged.
They specify 106,000 new outputs: 40,000 comparison, 16,000 budget screen,
50,000 schedule study. No generation has yet run at this note's creation.

Initial checks: dependencies satisfy `pip check`; 76 unit tests passed in
15.961 s, with the opt-in GPU test skipped. RTX 5080, driver 580.196.07,
677 GiB free on the research disk. This is a new environment/attempt, not a
resume of November's runs. Previous results remain intact.

## Interpretation fixed before outcomes

- The DPM++ interior update was checked against the data-prediction second
  multistep update in the [authors' implementation](https://github.com/LuChengTHU/dpm-solver/blob/main/dpm_solver_pytorch.py).
  The JiT-path endpoint fallbacks and unclamped denominator are explicitly
  identified adaptations; do not call this bit-for-bit parity with that code.
- Comparing uniform AB2 with powered, anchored AB2 changes both grid power
  and anchoring; it does not isolate anchoring alone. The planned same-power
  AB2/AB2h comparison also changes 25 to 24 intervals to hold the pass budget
  fixed. It is a fixed-cost start-up comparison, not an identical-grid ablation.
- Anchoring aligns a node with the guidance switch; it does not remove all
  effects of guidance or unequal allocation before it. Record actual CUDA
  grid nodes, evaluated times and active/inactive guidance counts.
- The convergence observations in `test_followup.py` concern its chosen
  smooth analytic field. They do not prove an order limit for every ODE or
  every second-order method, or explain pretrained-image FID causally.
- Retain the predeclared 0.1 FID comparison margin, 0.2 schedule margin and
  original quality/latency target. One comparison repeat and screens do not
  yield confidence intervals or select new finalists. Do not tune on outcomes.

A small accounting correction rejects AB2h budgets below its minimum four
passes instead of returning zero intervals. It changes no planned run.
Execution will use a clean frozen checkout, supervised workers, complete
image/metric audits and post-exit CUDA checks, with fresh output directories.

## Validated execution batch

The full suite now has 86 tests. All passed, including the opt-in real
pretrained GPU parity, metric extraction and clean-shutdown checks, in
45.165 seconds. Raw output is in `docs/test-results-followup-20261220.txt`.
The dry-run plan resolves to exactly 106,000 images with disjoint new ranges.

`run_followup.py` pins the unchanged protocol/config hashes, source and
checkpoint, qualifies real CUDA, checks every planned new sampler on the
checkpoint, then supervises generation/FID and independent health workers.
Resume accepts only fully audited matching stages; partial attempts remain
preserved. `export_followup.py` independently checks complete accepted stages,
retains raw timing repetitions and receipts, and reports each run separately.
It refuses a pending final export unless explicitly marked partial.

The analysis keeps the declared one-sided DPM++ win rule (more than 0.1 FID);
its otherwise-tied label is an operational protocol label, not a statistical
equivalence test. The signed difference and an adverse-direction flag remain
visible. The schedule margin is strictly more than 0.2 versus uniform AB2h.
No data have informed selection or threshold changes.

## Secondary schedule contrasts fixed before schedule outcomes

The budget screen has completed, but schedule generation is still running
and no schedule FIDs have been computed. Keep the primary predeclared
schedule decision unchanged: strict improvement greater than 0.2 versus
unanchored uniform `ab2h_24`. Also report these descriptive contrasts,
without adding selection thresholds or declaring a new finalist:

- `ab2h_24` versus `ab2h_24_a0.1` changes anchoring alone at the same
  method, interval count and grid power.
- Compare powered, anchored AB2h grids against `ab2h_24_a0.1` to describe
  power changes with the anchor held fixed.

These narrower contrasts help interpret the grid study; they do not supply
new held-out confirmation or remove the fixed-cost interval-count issue in
AB2 versus AB2h comparisons. Retain all ten planned rows.
