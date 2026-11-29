"""Atomic metadata, content identities and immutable artifact receipts. No CUDA."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def sha256(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(8*1024*1024),b''):h.update(block)
    return h.hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def write_json(path, value):
    path=Path(path)
    # A unique temporary file on the same filesystem makes replacement atomic.
    data=json.dumps(value,indent=2,allow_nan=False)+'\n'
    fd,tmp=tempfile.mkstemp(prefix='.'+path.name+'.',dir=path.parent)
    try:
        with os.fdopen(fd,'w') as stream:
            stream.write(data);stream.flush();os.fsync(stream.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)


def source_identity():
    files = sorted((ROOT/'src/jit_pilot').glob('*.py')) + sorted((ROOT/'scripts').glob('*.py'))
    hashes = {str(p.relative_to(ROOT)):sha256(p) for p in files}
    return dict(sha256=digest(hashes),files=hashes,
                git_revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip())


def make_identity(settings, checkpoint, upstream, environment):
    body=dict(settings=settings,checkpoint_sha256=sha256(checkpoint),upstream=upstream,
              source=source_identity(),environment=environment)
    return dict(**body,sha256=digest(body))


def verify_identity(manifest, identity):
    if manifest.get('identity',{}).get('sha256') != identity['sha256']:
        raise ValueError('Run identity differs: settings, checkpoint, source or environment changed')


def _generation_files(root,destination):
    excluded={destination,'audit.json','lifecycle.json','fid_screen.json','metric-worker.json','fid-artifacts.json'}
    return [p for p in sorted(root.rglob('*')) if p.is_file() and p.name not in excluded]


def make_receipt(directory, destination='artifacts.json'):
    root=Path(directory)
    files={str(p.relative_to(root)):sha256(p) for p in _generation_files(root,destination)}
    receipt=dict(schema_version=1,created=datetime.now(timezone.utc).isoformat(),files=files)
    write_json(root/destination,receipt)
    return receipt


def verify_receipt(directory, receipt_name='artifacts.json'):
    root=Path(directory).resolve();receipt=json.loads((root/receipt_name).read_text())
    if not receipt.get('files'):raise ValueError('Empty artifact receipt')
    if receipt_name=='artifacts.json':
        expected={str(p.relative_to(root)) for p in _generation_files(root,receipt_name)}
        if set(receipt['files'])!=expected:raise ValueError('Artifact receipt does not cover the complete generation inventory')
    elif receipt_name=='fid-artifacts.json' and set(receipt['files'])!={'fid_screen.json'}:
        raise ValueError('FID receipt must identify its complete metric report')
    for name,expected in receipt['files'].items():
        path=(root/name).resolve()
        if not path.is_relative_to(root) or not path.is_file() or sha256(path)!=expected:
            raise ValueError(f'Artifact hash differs or file missing: {name}')
    return receipt
