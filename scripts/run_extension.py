"""Execute the predeclared larger-sample and guidance extension on CUDA."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

from check_environment import qualify
from jit_pilot.audit import audit_run
from jit_pilot.extension import load_extension
from jit_pilot.environment import environments_match
from jit_pilot.recovery import pin_generation, import_generation, verify_stage_identity
from jit_pilot.lifecycle import execute_worker, verify_stage_worker
from jit_pilot.provenance import ROOT, sha256, source_identity, write_json
from jit_pilot.upstream import verify_source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', type=Path, default=ROOT/'configs/extension.json')
    parser.add_argument('--checkpoint', type=Path, default=ROOT/'checkpoints/jit-b-16.pth')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--import-generation', action='append', default=[], metavar='STAGE=RUN',
                        help='Explicitly audit/copy fully completed generation into a new attempt before new FID')
    parser.add_argument('--dry-run', action='store_true', help='Validate the frozen plan without CUDA or output writes')
    args = parser.parse_args()
    plan, stages, ranges = load_extension(args.plan)
    if args.dry_run:
        print(json.dumps(dict(stages=stages, noise_blocks=ranges,
            generated_images=sum(s['settings']['samples']*3 for s in stages)), indent=2))
        return
    checkpoint = args.checkpoint.resolve()
    checkpoint_hash = sha256(checkpoint)
    if checkpoint_hash != plan['checkpoint_sha256']:
        raise ValueError('Checkpoint SHA-256 differs from frozen extension plan')
    identity = dict(plan=plan, checkpoint_sha256=checkpoint_hash,
                    source=source_identity(), upstream=verify_source(ROOT/'vendor/official-jit'))
    out = args.output.resolve()
    previous = json.loads((out/'study.json').read_text()) if args.resume else None
    imports = {}
    for item in args.import_generation:
        name, path = item.split('=', 1)
        if name in imports or name not in {s['name'] for s in stages}:
            raise ValueError('Duplicate or unknown generation import stage')
        imports[name] = pin_generation(path)
    if previous and not imports:
        imports = previous['identity'].get('imports', {})
    if imports:
        identity['imports'] = imports
    if previous and previous['identity'] != identity:
        raise ValueError('Extension identity changed; start a new attempt')
    out.mkdir(parents=True, exist_ok=args.resume)
    if not args.resume:
        write_json(out/'study.json', dict(identity=identity, stages=stages))
        write_json(out/'noise-seed-ranges.json', ranges)
    state = dict(status='running', completed=[], started=datetime.now(timezone.utc).isoformat())
    if args.resume:
        old_state = json.loads((out/'status.json').read_text())
        state['started'] = old_state['started']
    def save():
        write_json(out/'status.json', state)
    try:
        save()
        qualification_dir = out/('qualification' if not args.resume else datetime.now(timezone.utc).strftime('qualification-%Y%m%dT%H%M%SZ'))
        environment = qualify(qualification_dir, checkpoint)['environment']
        if args.resume:
            previous_qualification = json.loads((out/'qualification/qualification.json').read_text())
            if not environments_match(previous_qualification['environment'], environment,
                    previous_qualification['probes'][0]['source'], identity['source']):
                raise ValueError('Environment changed; start a new attempt')
        def health(name, phase):
            result = qualify(out/f'{name}-after-{phase}', checkpoint, False)
            receipt = out/f'{name}-{phase}-worker.json'
            record = json.loads(receipt.read_text())
            record.update(gpu_health_after_stage=result['status'],
                environment_match=environments_match(environment, result['environment'],
                    identity['source'], result['probes'][0]['source']),
                environment_comparison='All dependencies/runtime fields exact; this project editable HEAD is checked through actual execution source')
            write_json(receipt, record)
            verify_stage_worker(receipt)
        for stage in stages:
            if source_identity() != identity['source']:
                raise ValueError('Source changed during the extension; next stage blocked')
            name, settings = stage['name'], stage['settings']
            directory = out/name
            state.update(stage=name, phase='validating'); save()
            print(f'Stage {name}: {settings["samples"]} paired images/configuration, CFG {settings["cfg"]}', flush=True)
            if directory.exists():
                if not args.resume:
                    raise ValueError('Stage directory exists; never overwrite')
                verify_stage_identity(directory, settings, identity)
                audit_run(directory, True, require_receipt=True)
                for phase in ['generation', 'fid']:
                    verify_stage_worker(out/f'{name}-{phase}-worker.json')
            else:
                write_json(out/f'{name}.json', settings)
                state['phase'] = 'generation'; save()
                if name in imports:
                    import_generation(imports[name], directory, settings, identity, environment)
                    print(f'Imported complete audited generation for {name}; original attempt preserved', flush=True)
                else:
                    execute_worker([sys.executable, '-m', 'jit_pilot.run', '--config', str(out/f'{name}.json'),
                        '--checkpoint', str(checkpoint), '--output', str(directory)],
                        out/f'{name}-generation.log', out/f'{name}-generation-worker.json', directory/'artifacts.json',
                        completion_key='files', completion_value=None, cwd=ROOT)
                audit_run(directory, require_receipt=True)
                verify_stage_identity(directory, settings, identity)
                health(name, 'generation')
                state['phase'] = 'fid'; save()
                execute_worker([sys.executable, '-m', 'jit_pilot.fid', '--run', str(directory)],
                    out/f'{name}-fid.log', out/f'{name}-fid-worker.json', directory/'fid-artifacts.json',
                    completion_key='files', completion_value=None, cwd=ROOT)
                health(name, 'fid')
                write_json(directory/'audit.json', audit_run(directory, True, require_receipt=True))
            state['completed'].append(name); state['phase'] = 'complete'; save()
            print(f'Accepted audited stage {name}', flush=True)
        state.update(status='complete', finished=datetime.now(timezone.utc).isoformat()); save()
    except BaseException as exc:
        state.update(status='interrupted' if isinstance(exc, KeyboardInterrupt) else 'failed', error=repr(exc)); save()
        raise


if __name__ == '__main__':
    main()
