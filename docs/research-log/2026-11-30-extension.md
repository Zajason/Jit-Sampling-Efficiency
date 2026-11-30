# Extension continuation — 30 November 2026

The user instructed continuation of the full extension and batch commits.

## Completed generation and controller stop

The first attempt, `results/extension-20261129-001`, generated all 30,000 images
for primary repeat 1 at seed 20301106. Its manifest is complete, all PNGs and
receipts pass the full independent audit, and its execution source is
`35f92e48db7f3d2c1058c5acae755b5b859c4f4d` with an empty Git diff. The generation
worker exited cleanly (return code 0, supervised wall time 4266.736008514 s).
That wall time includes generation and untimed work and is not sampler latency.
The subsequent health worker also exited cleanly and CUDA was healthy.

The controller stopped before FID because raw `pip freeze` changed the editable
project line from checkout revision `35f92e4` to `5ead3d1` while presentation
commits were published from the other checkout. Actual imported code remained
frozen at `35f92e4`. All other environment fields and all real dependency lines
matched exactly. This was a comparison bug, not a failed CUDA generation.
The old failed status, false environment-match flag and complete data remain
unchanged as evidence. No FID outcome informed the recovery design.

## Separate corrective batches

- `8fa8b66`: retain raw inventories, normalize only this project's live editable
  HEAD for dependency comparison, and separately require exact imported-source
  identity. All 57 CPU-suite tests ran successfully, one GPU check skipped.
- `9ecd9d5`: explicitly audit/copy complete generation into a new attempt, with
  pinned original evidence and exact generation-code fingerprints. All 64
  tests passed including real pretrained CUDA checks, 18.004 seconds.
- The actual 30,000-image dataset passed image/count/label/timing/receipt audit.
  Actual recovery metadata validation against a fresh healthy CUDA environment
  also passed. No generation module, official file or scientific setting changed.

See `docs/decisions/002-editable-environment-and-generation-recovery.md` for the
acceptance rules. Raw test output is retained in
`docs/test-results-extension-recovery-20261130.txt`.

## New attempt

Run from a new clean frozen worktree. Use a new output directory
`results/extension-20261130-002` and explicitly import only repeat 1's complete
generation. Its original manifest and execution revision remain intact. Compute
FID afresh, then generate repeats 2/3 and both paired guidance conditions.
There are still 102,000 unique planned extension images; the imported files
are copies of the same 30,000 generated outputs, not additional independent
images or a new repeat. Qualify before execution and after every GPU stage.

```bash
TORCH_HOME=/mnt/research/jit-sampling/torch-cache \
MPLCONFIGDIR=/mnt/research/jit-sampling/matplotlib OMP_NUM_THREADS=8 \
PYTHONPATH=/mnt/research/jit-sampling/extension-frozen-20261130/src \
.venv/bin/python -u scripts/run_extension.py \
  --checkpoint checkpoints/jit-b-16.pth \
  --output results/extension-20261130-002 \
  --import-generation replication-1=/mnt/research/jit-sampling/results/extension-20261129-001/replication-1
```

Frozen continuation revision: `d74c8e8`. The new controller started at
`2026-11-30T07:34:37.437581+00:00`. Its qualification, complete-generation import,
new CUDA health check, GPU FID and post-FID health check all passed. The FID
worker exited cleanly in 83.858424494 seconds of supervised wall time. This is
metric-stage wall time, excluded from sampler timing.

## First accepted primary repeat

Seed 20301106, 10,000 balanced images/configuration, CFG 3:

| Method | Sampler ms/image | Speedup | FID | FID/reference | Observed combined target |
|---|---:|---:|---:|---:|---|
| Heun-50 | 259.695136 | 1.000000 | 6.039585626 | 1.000000000 | Reference |
| Euler-25 | 65.352977 | 3.973731 | 7.666530621 | 1.269380235 | Miss |
| AB2-25 | 65.916983 | 3.939730 | 6.660230172 | 1.102762770 | Miss |

AB2 retains approximately 3.94x acceleration and improves on equal-cost Euler,
but its observed FID ratio is just above the predeclared 1.10 limit in this
repeat. Keep this miss; do not change the threshold or tune candidates. The
two remaining primary repeats and both exploratory guidance conditions are
pending. One completed repeat has no estimated repeat SD. Do not compare its
raw FID to the earlier 5,000-image estimates as model improvement.

First compact snapshot:
`docs/experiment-artifacts/extension-20261130-replication-1/`. Its archive receipt
verifies the compact payload, including the original failed-status/worker/
qualification evidence and the explicit import record. Full original and
copied PNG sets remain on disk. The paired grid and measured figure were
visually inspected. Repeat 2 generation is now underway in the frozen worktree.

## Second accepted primary repeat

Seed 20321106, 10,000 balanced images/configuration, CFG 3:

| Method | Sampler ms/image | Speedup | FID | FID/reference | Observed combined target |
|---|---:|---:|---:|---:|---|
| Heun-50 | 260.480625 | 1.000000 | 6.094885964 | 1.000000000 | Reference |
| Euler-25 | 65.074580 | 4.002801 | 7.664025321 | 1.257451799 | Miss |
| AB2-25 | 65.830944 | 3.956811 | 6.653704638 | 1.091686486 | Meet |

Generation and FID exited cleanly, with healthy CUDA checks and matching actual
source/dependencies. The generation worker's supervised wall time was
4407.185521491 seconds; FID's was 82.767026361 seconds, both distinct from the
sampler-only measurements above. The only raw environment-field difference
across the published evidence commit was the editable project inventory line;
the corrected comparison passed while both actual execution sources remained
`d74c8e8`. This exercises the metadata fix in the long GPU run.

AB2 meets the observed target in one of two 10,000-image repeats so far. Its
paired ratios are 1.102762770 and 1.091686486, with speedups 3.939730 and
3.956811. Euler misses in both. Do not hide the first miss with an average:
the current evidence straddles the chosen ratio threshold. Descriptive FID
mean/SD after two repeats: Heun 6.067236/0.039103, Euler 7.665278/0.001772,
AB2 6.656967/0.004614. These are not confidence intervals.

Second cumulative snapshot:
`docs/experiment-artifacts/extension-20261130-replication-2/`. Its hashes and
measured figure were checked. The earlier snapshot is unchanged. Repeat 3
generation is underway; both guidance checks remain pending.

## Third accepted primary repeat

Seed 20341106, 10,000 balanced images/configuration, CFG 3:

| Method | Sampler ms/image | Speedup | FID | FID/reference | Observed combined target |
|---|---:|---:|---:|---:|---|
| Heun-50 | 258.235503 | 1.000000 | 6.036074479 | 1.000000000 | Reference |
| Euler-25 | 65.078762 | 3.968046 | 7.680392744 | 1.272415172 | Miss |
| AB2-25 | 65.149807 | 3.963719 | 6.630061585 | 1.098406192 | Meet |

Both workers exited cleanly with healthy CUDA checks. Generation supervised
wall time was 4502.171950030 seconds; FID was 95.206929523 seconds, distinct
from sampler-only timing. Source remained the clean frozen `d74c8e8`; dependency
and source-aware environment checks passed.

All 90,000 primary images are accepted. AB2 meets the target in two of three
repeats, Euler in none. The first AB2 miss remains visible. Descriptive means,
sample SD and ranges are in experiment-results.md; they are not confidence
intervals. No method, threshold or settings were changed on these outcomes.

Snapshot `docs/experiment-artifacts/extension-20261130-primary-complete/` has
93 verified payload files. Its measured figure and third paired grid were
visually inspected. It is explicitly partial because both guidance stages
remain pending. CFG 1 generation has started; publishing used the frozen
exporter after that stage completed its sampler timing rounds.

## First exploratory guidance condition accepted

CFG 1, seed 20361106, 2,000 balanced images/configuration:

| Method | Sampler ms/image | Speedup | FID | FID/reference | Observed combined target |
|---|---:|---:|---:|---:|---|
| Heun-50 | 256.779400 | 1.000000 | 44.335750077 | 1.000000000 | Reference |
| Euler-25 | 65.058568 | 3.946896 | 50.199741562 | 1.132263275 | Miss |
| AB2-25 | 64.835966 | 3.960447 | 47.536666540 | 1.072197188 | Meet |

Generation/FID exited cleanly; subsequent CUDA health checks passed, with
matching source-aware environments. Supervised generation wall time was
946.612120139 seconds and FID was 21.502731854 seconds, excluded from sampler
timing. This is one exploratory repeat, not a primary repeat or a robustness
guarantee. Its outcome does not change the three primary results.

Direct comparison of both guidance stages' saved pairs and manifest settings
confirmed exactly 2,000 identical records and controls differing only in CFG.
CFG 5 generation is underway. The four-stage cumulative snapshot
`docs/experiment-artifacts/extension-20261130-cfg1-complete/` contains 114
verified payload files; the primary summaries match the earlier primary-only
snapshot exactly. Its measured figure and paired grid were visually inspected.
The frozen exporter ran after CFG 5's timing rounds, during image generation.

## Final exploratory condition and completed extension

CFG 5, seed 20361106, 2,000 balanced images/configuration:

| Method | Sampler ms/image | Speedup | FID | FID/reference | Observed combined target |
|---|---:|---:|---:|---:|---|
| Heun-50 | 273.642123 | 1.000000 | 20.324155113 | 1.000000000 | Reference |
| Euler-25 | 69.349375 | 3.945848 | 21.893066876 | 1.077194440 | Meet |
| AB2-25 | 69.902334 | 3.914635 | 21.033537333 | 1.034903405 | Meet |

Generation/FID workers exited cleanly with healthy CUDA checks and matching
environments. Supervised generation wall time was 906.257969502 seconds; FID
was 20.994870465 seconds. These are not sampler latency. Euler passes the
observed target in this condition; do not generalize its primary misses to
all guidance settings. Both guidance comparisons have one repeat only.

The controller finished at `2026-11-30T10:40:43.389516+00:00`, status complete,
all five stages accepted, process return code 0. A direct final metadata check
confirmed 102,000 benchmark outputs, all ten clean generation/FID exits and
healthy subsequent probes, exact checkpoint/source pins, empty execution diffs
and byte-identical guidance pair inventories. The current frozen worktree is
clean. The first 30,000 outputs retain source `35f92e4`; all later generation
retains `d74c8e8`. Recovery copies do not add outputs or repeats.

Full export `docs/experiment-artifacts/extension-20261130-complete/` was made
without `--allow-partial`; its 134 payload hashes passed independent checking.
Primary summaries exactly match the primary-only snapshot. The full measured
figure and CFG 5 paired grid were visually inspected. Earlier archives remain
unchanged. The project total is 172,384 benchmark outputs including the
original study; qualification/timing overhead is not counted as generation.

The combined primary target is met by AB2 in two of three repeats, Euler in
none. Both AB2 guidance checks pass, but they cannot establish broad robustness.
The proposal study and requested extension are complete; further sample-size,
model and uncertainty work would be a separate research scope. Final deck
rendering and repository integration follow in separate publication batches.

## Presentation delivery and integration preparation

The six-slide extension deck was built only after all five accepted stages
were exported. Package, geometry, reference-font, native-table and fresh-import
checks passed. All six exact final-file renders were visually inspected.
An independent Python OOXML check matched all 24 table cells, both guidance
ratios, primary target counts and retained H2/negative result to audited data.
The delivered PPTX SHA-256 is
`59214993344128570a5e7486d16a742b684003f792dabb38cf64df6c8eb47480`.
No desktop PowerPoint rendering is claimed.

The original `presentation-20261129.pptx` hash remains
`aa7224191d80e3965555d611f22ca8e6b394bcacef319fe647199e6e579388bc`.
The extension copy is a new file; its matching render/provenance archive is
separate from the final measured archive. Only slide 6 contains measured
results. Prior 5,000-image results remain separate from the extension means.

Result batch `36dda04` was pushed before presentation publication. Remote
main was fetched at `98910b8`; its file tree exactly matches the original
`fb254f2` baseline. Preserve its newer history and all extension batches in
a normal non-squashed merge after final branch CI succeeds.
