"""Supervise the three unchanged December configs with audited CUDA workers."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import subprocess
import sys
from check_environment import qualify
from jit_pilot.audit import audit_run
from jit_pilot.environment import environments_match
from jit_pilot.followup import load_followup, verify_followup_stage, CHECKPOINT
from jit_pilot.lifecycle import execute_worker, verify_stage_worker
from jit_pilot.provenance import ROOT, sha256, source_identity, write_json
from jit_pilot.upstream import verify_source


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--checkpoint', type=Path, default=ROOT/'checkpoints/jit-b-16.pth')
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--resume', action='store_true')
    p.add_argument('--dry-run', action='store_true')
    a=p.parse_args();plan,ranges=load_followup();stages=plan['stages']
    if a.dry_run:
        print(json.dumps(dict(plan=plan, noise_ranges=ranges, generated_images=sum(s['settings']['samples']*len(s['configurations']) for s in stages)),indent=2));return
    checkpoint=a.checkpoint.resolve()
    if sha256(checkpoint)!=CHECKPOINT:raise ValueError('Official checkpoint differs')
    if subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True).strip():
        raise ValueError('Run from a clean frozen checkout')
    identity=dict(plan=plan,checkpoint_sha256=CHECKPOINT,source=source_identity(),upstream=verify_source(ROOT/'vendor/official-jit'))
    out=a.output.resolve()
    previous=json.loads((out/'study.json').read_text()) if a.resume else None
    if previous and previous['identity']!=identity:raise ValueError('Follow-up identity differs; start a new attempt')
    out.mkdir(parents=True,exist_ok=a.resume)
    if not a.resume:
        write_json(out/'study.json',dict(identity=identity,stages=stages));write_json(out/'noise-seed-ranges.json',ranges)
        shutil.copy2(ROOT/'docs/followup-protocol.md',out/'declared-protocol.md')
    state=dict(status='running',completed=[],started=datetime.now(timezone.utc).isoformat())
    if a.resume:state['started']=json.loads((out/'status.json').read_text())['started']
    def save():write_json(out/'status.json',state)
    try:
        save()
        q=out/('qualification' if not a.resume else datetime.now(timezone.utc).strftime('qualification-%Y%m%dT%H%M%SZ'))
        environment=qualify(q,checkpoint)['environment']
        if a.resume:
            before=json.loads((out/'qualification/qualification.json').read_text())
            if not environments_match(before['environment'],environment,before['probes'][0]['source'],identity['source']):
                raise ValueError('Environment differs; start a new attempt')
        probe=q/'new-methods';probe.mkdir()
        execute_worker([sys.executable,'-m','jit_pilot.followup_probe','--checkpoint',str(checkpoint),'--output',str(probe/'probe.json')],
            probe/'probe.log',probe/'worker.json',probe/'probe.json',timeout=300,cwd=ROOT)
        probe_health=qualify(probe/'after',checkpoint,False)
        result=json.loads((probe/'worker.json').read_text());result.update(gpu_health_after_stage=probe_health['status'],
            environment_match=environments_match(environment,probe_health['environment'],identity['source'],probe_health['probes'][0]['source']))
        write_json(probe/'worker.json',result);verify_stage_worker(probe/'worker.json')
        for stage in stages:
            if source_identity()!=identity['source']:raise ValueError('Execution source changed')
            name=stage['name'];directory=out/name
            state.update(stage=name,phase='validating');save()
            print('Stage '+name,flush=True)
            if directory.exists():
                if not a.resume:raise ValueError('Stage exists; never overwrite')
                verify_followup_stage(directory,stage,identity);audit_run(directory,True,require_receipt=True)
                for phase in ['generation','fid']:verify_stage_worker(out/f'{name}-{phase}-worker.json')
            else:
                shutil.copy2(ROOT/stage['config'],out/f'{name}.json')
                for phase in ['generation','fid']:
                    state['phase']=phase;save()
                    command=([sys.executable,'-m','jit_pilot.run','--config',str(out/f'{name}.json'),'--checkpoint',str(checkpoint),'--output',str(directory)]
                        if phase=='generation' else [sys.executable,'-m','jit_pilot.fid','--run',str(directory)])
                    receipt=out/f'{name}-{phase}-worker.json'
                    execute_worker(command,out/f'{name}-{phase}.log',receipt,directory/('artifacts.json' if phase=='generation' else 'fid-artifacts.json'),completion_key='files',completion_value=None,cwd=ROOT)
                    verify_followup_stage(directory,stage,identity)
                    audit_run(directory,phase=='fid',require_receipt=True)
                    health=qualify(out/f'{name}-after-{phase}',checkpoint,False)
                    worker=json.loads(receipt.read_text());worker.update(gpu_health_after_stage=health['status'],
                        environment_match=environments_match(environment,health['environment'],identity['source'],health['probes'][0]['source']))
                    write_json(receipt,worker);verify_stage_worker(receipt)
                write_json(directory/'audit.json',audit_run(directory,True,require_receipt=True))
            state['completed'].append(name);state['phase']='complete';save()
            print('Accepted audited stage '+name,flush=True)
        state.update(status='complete',finished=datetime.now(timezone.utc).isoformat());save()
    except BaseException as exc:
        state.update(status='interrupted' if isinstance(exc,KeyboardInterrupt) else 'failed',error=repr(exc));save();raise


if __name__=='__main__':main()
