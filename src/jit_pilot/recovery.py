"""Explicitly import complete generation into a new audited attempt, never partial PNGs."""
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil

from .audit import audit_run
from .environment import dependency_environment, environments_match
from .provenance import digest, sha256, write_json

GENERATION_FILES = tuple('src/jit_pilot/'+name+'.py' for name in
    ['run', 'samplers', 'schedules', 'config', 'accounting', 'upstream', 'provenance'])


def generation_fingerprint(source):
    files = source['files']
    if source['sha256'] != digest(files) or any(name not in files for name in GENERATION_FILES):
        raise ValueError('Invalid generation source identity')
    return {name: files[name] for name in GENERATION_FILES}


def pin_generation(directory):
    source = Path(directory).resolve(); parent = source.parent; name = source.name
    paths = dict(manifest=source/'manifest.json', artifacts=source/'artifacts.json',
        worker=parent/f'{name}-generation-worker.json', parent_study=parent/'study.json',
        origin_status=parent/'status.json', before=parent/'qualification/qualification.json',
        after=parent/f'{name}-after-generation/qualification.json',
        health_worker=parent/f'{name}-after-generation/health-worker.json')
    return dict(source=str(source), files={key:dict(path=str(path), sha256=sha256(path))
                                          for key, path in paths.items()})


def read_pinned(request, key):
    item = request['files'][key]; path = Path(item['path'])
    if sha256(path) != item['sha256']:
        raise ValueError('Pinned generation import changed: '+key)
    return json.loads(path.read_text())


def validate_import_metadata(manifest, parent, worker, before, after, health_worker,
                             settings, identity, environment):
    if (manifest['status'] != 'complete' or manifest['settings'] != settings
            or manifest['checkpoint_sha256'] != identity['checkpoint_sha256']
            or manifest['upstream'] != identity['upstream']
            or parent['identity']['plan'] != identity['plan']
            or manifest['identity']['source'] != parent['identity']['source']):
        raise ValueError('Imported generation settings, checkpoint, upstream or source differ')
    original_source = manifest['identity']['source']
    if generation_fingerprint(original_source) != generation_fingerprint(identity['source']):
        raise ValueError('Generation implementation changed; cannot import the original images')
    if not (worker.get('artifacts_complete') is True and worker.get('worker_exit') == 'clean'
            and worker.get('returncode') == 0 and worker.get('gpu_health_after_stage') == 'healthy'):
        raise ValueError('Imported generation requires complete artifacts, clean exit and healthy CUDA')
    if not (health_worker.get('artifacts_complete') is True
            and health_worker.get('worker_exit') == 'clean' and health_worker.get('returncode') == 0):
        raise ValueError('Original CUDA health worker did not finish cleanly')
    if before.get('status') != 'healthy' or after.get('status') != 'healthy':
        raise ValueError('Original qualification or health is incomplete')
    for qualification in [before, after]:
        if not qualification['probes'] or any(p.get('status') != 'complete' or p.get('source') != original_source for p in qualification['probes']):
            raise ValueError('Original probe source or completion differs')
    if not environments_match(before['environment'], after['environment'], original_source, original_source):
        raise ValueError('Actual original dependencies or runtime changed')
    if dependency_environment(before['environment']) != dependency_environment(environment):
        raise ValueError('Current dependencies or runtime differ from imported generation')
    if dependency_environment({'installed_packages':manifest['packages']}) != dependency_environment(
            {'installed_packages':before['environment']['installed_packages']}):
        raise ValueError('Generation dependency inventory differs from qualification')
    for key in ['gpu', 'cuda', 'platform']:
        if manifest[key] != before['environment'][key]:
            raise ValueError('Generation hardware/runtime differs from qualification')
    return original_source


def import_generation(request, directory, settings, identity, environment):
    source = Path(request['source']); directory = Path(directory)
    if (source/'fid_screen.json').exists():
        raise ValueError('Import expects complete generation awaiting new FID, not an existing metric stage')
    records = {key:read_pinned(request, key) for key in request['files']}
    original_source = validate_import_metadata(records['manifest'], records['parent_study'], records['worker'],
        records['before'], records['after'], records['health_worker'], settings, identity, environment)
    audit_run(source, require_receipt=True)
    shutil.copytree(source, directory)  # Independent copies preserve the stopped attempt untouched.
    audit_run(directory, require_receipt=True)
    evidence = directory.parent/f'{directory.name}-import-evidence'; evidence.mkdir()
    for key in ['worker', 'parent_study', 'origin_status', 'before', 'after', 'health_worker']:
        write_json(evidence/f'{key}.json', records[key])
    record = dict(status='verified-complete-generation-import', created=datetime.now(timezone.utc).isoformat(),
        request=request, original_source=original_source, controller_source=identity['source'],
        manifest_sha256=sha256(directory/'manifest.json'), artifacts_sha256=sha256(directory/'artifacts.json'),
        generation_files=generation_fingerprint(original_source),
        evidence_files={p.name:sha256(p) for p in sorted(evidence.iterdir())},
        reason='Original generation and CUDA health completed cleanly; only live editable checkout HEAD differed in raw pip freeze. Exact generation code and all other environment fields match.')
    write_json(directory.parent/f'{directory.name}-generation-import.json', record)
    worker = dict(records['worker'], environment_match=True, imported_generation=True,
        import_record=f'{directory.name}-generation-import.json',
        environment_comparison='Narrow editable-HEAD normalization plus identical generation implementation; raw original records preserved')
    write_json(directory.parent/f'{directory.name}-generation-worker.json', worker)
    return record


def verify_stage_identity(directory, settings, identity):
    directory = Path(directory)
    manifest = json.loads((directory/'manifest.json').read_text())
    if (manifest['settings'] != settings or manifest['checkpoint_sha256'] != identity['checkpoint_sha256']
            or manifest['upstream'] != identity['upstream']):
        raise ValueError('Extension stage settings/checkpoint/upstream differ')
    imported = directory.parent/f'{directory.name}-generation-import.json'
    if not imported.exists():
        if directory.name in identity.get('imports', {}):
            raise ValueError('Explicit generation import record is missing')
        if manifest['identity']['source'] != identity['source']:
            raise ValueError('Extension stage source differs')
        return
    record = json.loads(imported.read_text())
    if (record.get('status') != 'verified-complete-generation-import'
            or record['controller_source'] != identity['source']
            or record['original_source'] != manifest['identity']['source']
            or record['request'] != identity.get('imports', {}).get(directory.name)
            or record['manifest_sha256'] != sha256(directory/'manifest.json')
            or record['artifacts_sha256'] != sha256(directory/'artifacts.json')
            or record['generation_files'] != generation_fingerprint(identity['source'])
            or record['generation_files'] != generation_fingerprint(record['original_source'])):
        raise ValueError('Imported stage identity or immutable receipt differs')
    evidence = directory.parent/f'{directory.name}-import-evidence'
    if set(record['evidence_files']) != {p.name for p in evidence.iterdir()}:
        raise ValueError('Imported generation evidence inventory differs')
    for name, expected in record['evidence_files'].items():
        if Path(name).name != name or sha256(evidence/name) != expected:
            raise ValueError('Imported generation evidence changed')
