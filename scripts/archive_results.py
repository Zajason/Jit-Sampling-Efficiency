"""Publish compact evidence from audited runs; leave full sample sets untouched."""
import argparse
import json
import re
import shutil
from pathlib import Path
from jit_pilot.audit import audit_run
from jit_pilot.lifecycle import verify_stage_worker
from jit_pilot.provenance import write_json,sha256,verify_receipt

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--study',type=Path,required=True);p.add_argument('--figures',type=Path)
p.add_argument('--intermediates',type=Path,help='Separately captured untimed conditional-prediction grids')
p.add_argument('--output',type=Path,required=True);a=p.parse_args()
# Audit before creating any public archive; cannot overwrite an older archive.
reports={}
for run in sorted(a.study.glob('final-*')):
    if run.is_dir() and re.fullmatch(r'final-\d+',run.name):
        reports[run.name]=audit_run(run,True,require_receipt=True)
        for phase in ['generation','fid']:
            verify_stage_worker(a.study/f'{run.name}-{phase}-worker.json')
if not reports:raise ValueError('No completed final runs to archive')
if a.intermediates:
    verify_receipt(a.intermediates)
    capture=json.loads((a.intermediates/'manifest.json').read_text())
    if capture.get('status')!='complete' or capture.get('timed') is not False:raise ValueError('Expected complete untimed captures')
a.output.mkdir(parents=True,exist_ok=False)
for name,report in reports.items():
    dest=a.output/name;dest.mkdir()
    for filename in ['manifest.json','summary.csv','timings.json','pairs.json','report.md','paired_grid.png','fid_screen.json','fid-artifacts.json','artifacts.json','audit.json']:
        path=a.study/name/filename
        if path.exists():shutil.copy2(path,dest/filename)
for path in a.study.iterdir():
    if path.is_file() and path.suffix in ['.json','.jsonl']:shutil.copy2(path,a.output/path.name)
    if path.is_dir() and (path.name.startswith('qualification') or '-after-' in path.name):
        shutil.copytree(path,a.output/path.name)
if a.figures:shutil.copytree(a.figures,a.output/'figures')
if a.intermediates:shutil.copytree(a.intermediates,a.output/'intermediates')
write_json(a.output/'archive.json',dict(status='verified-metadata-and-selected-grids',runs=reports,
    files={str(p.relative_to(a.output)):sha256(p) for p in sorted(a.output.rglob('*')) if p.is_file()},
    note='Full sample PNGs remain in the original study directories; image receipts reference those originals.'))
print(a.output)
