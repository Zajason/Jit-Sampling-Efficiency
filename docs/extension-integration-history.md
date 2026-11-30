# Extension commit map and issue reproduction

The extension uses separate protocol, execution, correction and evidence
commits. All published history and earlier result snapshots remain preserved.

| Commit | Scope |
|---|---|
| `6ae6490` | Freeze the larger-sample and paired-guidance protocol before generation |
| `0dac628` | Implement validated extension execution, analysis/export and regression tests |
| `35f92e4` | Record qualification and launch instructions; source of the first 30,000 generated images |
| `f5f1c9d` | Prepare the separate six-slide extension presentation and launch record |
| `5ead3d1` | Fix the native-table style API before final presentation generation |
| `8fa8b66` | Fix false dependency drift from the editable checkout's live Git revision |
| `9ecd9d5` | Add explicit complete-generation recovery with source and evidence verification |
| `d74c8e8` | Apply the source-aware check to both controllers and document recovery; frozen continuation source |
| `36cee81` | Publish primary repeat 1, including its observed target miss |
| `dfe81d9` | Publish primary repeat 2, including its target pass and the mixed two-repeat evidence |

Later evidence and presentation commits follow these in the branch history.
Use `git log --oneline fb254f2..HEAD` and `git show <commit>` to inspect them.
The running continuation stays at `d74c8e8`, even while documentation and data
commits advance the publishing checkout. The generation modules are byte-identical
between `35f92e4` and `d74c8e8`; imported repeat 1 retains its original source.

## Reproduce the real comparison bug without a GPU

The first snapshot contains the actual original before/after qualification
records. This command prints `False` for raw environment equality and `True`
for the corrected comparison, with identical actual execution source:

```bash
PYTHONPATH=src python - <<'PY'
import json
from pathlib import Path
from jit_pilot.environment import environments_match
root = Path('docs/experiment-artifacts/extension-20261130-replication-1/replication-1-import-evidence')
before = json.loads((root / 'before.json').read_text())
after = json.loads((root / 'after.json').read_text())
print(before['environment'] == after['environment'])
print(environments_match(before['environment'], after['environment'],
                         before['probes'][0]['source'], after['probes'][0]['source']))
PY
```

This does not bypass other dependency changes. The narrow normalization applies
only to this project's editable metadata line, and execution source is checked
independently. Tests reject changes to dependencies, evaluator revision,
driver, threads, actual source and generation fingerprints. The original
failed worker/status records remain in the snapshot; the recovery record
explains admission into the new attempt. See decision 002 and the dated logs.

## Locating result questions

Read `measurements.csv` and `extension-summary.json` for per-repeat values and
target outcomes. Inspect each run's raw `timings.json`, `fid_screen.json`,
manifest, receipts and worker-health records for the underlying evidence.
`archive.json` checksums the compact published payload; the full per-run image
receipts refer to the preserved local datasets. Primary and guidance cohorts
stay separate, and cumulative snapshots must never be pooled as new repeats.
