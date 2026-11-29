# Larger-sample and guidance extension

## Authorization and predeclaration

After completion and merge of the original study, the user requested an
extension with commits in batches and selected the full proposed compute scope.
Protocol/plan commit: `6ae6490`. Implementation is separate from that protocol
and from any later measured evidence. No extension images existed when the
questions, finalists, counts, seeds, guidance conditions and thresholds were
declared.

Planned: three independent balanced 10,000-image repeats/configuration at CFG 3,
then two paired 2,000-image guidance conditions at CFG 1 and 5. Configurations
remain Heun-50, Euler-25 and AB2-25. Total planned images: 102,000. Estimate:
roughly four hours on the RTX 5080, based on prior measurements. No claim of
new timing or quality is made before the runs finish.

## Dependencies and checks before execution

- `python -m pip check`: no broken requirements.
- All eight official source/statistics hashes match the pinned upstream.
- Checkpoint SHA-256 remains
  `4ebcf24698748548d13bef1b4c3b26c72c6ec2bc633002b3f558697920cb2695`.
- Frozen selection SHA-256 is
  `63124edd9f0c29196eda2a2341a2cfd2086748b40cb9e5c7523943847eb29e82`.
- Existing CUDA 13.0 PyTorch environment, pinned FID fork and cached metric
  weights are available; no new dependency installation was required.
- Research volume has approximately 691 GiB free before this extension.
- CPU suite: 52 tests ran, one optional GPU check skipped, 5.187 seconds.
- Final suite including the additional pending-export regression and opt-in
  pretrained GPU checks: **53 tests passed**, 17.931 seconds.
- The GPU checks cover real official pretrained parity, finite reference output,
  CUDA feature extraction and clean process shutdown. They are qualification
  probes, not extension benchmark outcomes.

Test command:

```bash
TORCH_HOME=/mnt/research/jit-sampling/torch-cache \
MPLCONFIGDIR=/mnt/research/jit-sampling/matplotlib OMP_NUM_THREADS=8 \
JIT_RUN_GPU_TESTS=1 .venv/bin/python -m unittest discover -s tests -v
```

## Execution arrangement

Use a dedicated clean worktree pinned after implementation and launch notes
are committed, with the existing virtual environment, vendor snapshot,
checkpoint and results volume linked into it. Set `PYTHONPATH` to that
worktree's `src` so the editable installation cannot resolve to a changing
checkout. This keeps every worker's Git revision and source-file hashes fixed
while compact evidence is published in separate batches on the working branch.
The exact worktree revision and output directory will be recorded with the
first completed evidence batch. Full raw PNGs remain local.

No official sampler or existing sampling/timing behavior was modified. The
extension uses its own plan validation, supervised controller, analysis and
exporter. Three primary repeats are summarized together; guidance conditions
share a noise/label block intentionally and are never counted as independent
primary repeats. Incomplete snapshots list pending stages explicitly.

## Launch

- Frozen execution revision: `35f92e48db7f3d2c1058c5acae755b5b859c4f4d`.
- Worktree: `/mnt/research/jit-sampling/extension-frozen-20261129`.
- New raw output: `results/extension-20261129-001` on the research volume.
- Controller started at `2026-11-29T19:49:26.110992+00:00`.
- Full tensor/model/metric/health qualification completed with clean exits.
- Protocol, implementation and launch-record pushes each passed CPU CI.
- The first primary generation stage started. No extension FID was available
  when this launch record was written.

The PowerPoint update source is prepared separately under the proposal
directory. It requires all five accepted stages, three 10,000-image primary
repeats and a complete checksummed archive before it can populate the final
deck. It preserves the earlier deck and its six-slide format, uses a native
editable results table, and labels guidance checks as exploratory. JavaScript
syntax checking passes; final rendering and numerical checks await real data.
