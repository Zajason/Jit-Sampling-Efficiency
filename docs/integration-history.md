# Reviewable study integration

Prepared on 29 November 2026 at the request to separate commits for debugging,
then push and merge. The original published branch
`codex/reliable-study-execution` is preserved at `241e149`. No published history
was rewritten. The GPU experiment source checkpoint `141220b` remains an
ancestor of the integration branch because the run manifests identify it.

## Commit order

| Commit | Scope | Verification |
|---|---|---|
| `141220b` | Original frozen GPU execution implementation and research plan | Original qualification and GPU run records retained |
| `c3dc64f` | Complete artifact receipts and metric/summary audits | 38 tests ran, one optional GPU test skipped |
| `1d81370` | Worker cancellation, stage acceptance and environment capture | 41 tests ran, one optional GPU test skipped |
| `4bcf0ba` | Safe resume, stage reuse and archive/export integration | 43 tests ran, one optional GPU test skipped |
| `52957ca` | Observed dependency environment and original test logs | Unmodified records from the completed GPU study |
| `cd40642` | Both held-out repeats, figures and selected image evidence | All 95 archived payload checksums verified |
| `1a5931e` | Updated editable presentation and build source | Bytes match the previously rendered and validated deck |
| Following documentation commit | Results interpretation, literature, validation and this map | All pre-existing tracked content matches `241e149` |

Each code step ran `python -m unittest discover -s tests -v` through the project
virtual environment, with `OMP_NUM_THREADS=8`. The final code tree is identical
to `d8f1716`; the complete reconstructed deliverables match `241e149`, with this
commit map as the only additional file. These checks do not rerun the GPU
experiments or replace their recorded source identities.

## Finding and isolating issues

Use the commit scopes above to inspect an individual change with
`git show <commit>`. For a code regression, use
`git bisect start 4bcf0ba 141220b`, followed by
`git bisect run .venv/bin/python -m unittest discover -s tests -v`, then
`git bisect reset`. A bisect identifies the first failing tested revision; if
all commits pass, reproduce the specific issue in a regression test first.
Test logs, measured outputs and claims remain separate so documentation or
presentation corrections do not imply that experiments were rerun.

The integration branch is `codex/reviewable-study-integration`. Merge it into
`main` with a merge commit, preserving the individual commits instead of
squashing them. Keep both published branches to preserve the original audit
trail and the reviewable integration history.
