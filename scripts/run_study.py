"""Sequential audited GPU study; reuse immutable selection, never partial outputs."""
import argparse
from dataclasses import asdict
from datetime import datetime,timezone
import json
from pathlib import Path
import sys
from jit_pilot.accounting import expected_network_passes
from jit_pilot.audit import audit_run,verify_fid_report
from jit_pilot.config import resolve_settings,validate_noise_ranges
from jit_pilot.environment import environments_match
from jit_pilot.lifecycle import execute_worker,verify_stage_worker
from jit_pilot.provenance import ROOT,write_json,sha256,source_identity,digest
from jit_pilot.samplers import CONFIGS,Configuration
from jit_pilot.upstream import verify_source
from check_environment import qualify


def settings_for(configs,seed,samples,plan):
    known={c.name for c in CONFIGS}
    settings={k:plan[k] for k in ['batch_size','warmup','repeats','precision','cfg']}
    settings.update(description='Controlled study stage; frozen settings',samples=samples,seed=seed,
        configurations=[c.name for c in configs],additional_configurations=[asdict(c) for c in configs if c.name not in known])
    resolve_settings(settings)
    return settings


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--checkpoint',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--plan',type=Path,default=ROOT/'configs/study.json')
    p.add_argument('--selection',type=Path,help='Import frozen finalists from a completed screen/validation study')
    p.add_argument('--resume',action='store_true',help='Reuse only audited complete stages with identical source/environment identity')
    p.add_argument('--select-only',action='store_true',help='Save selection without final GPU evaluation')
    a=p.parse_args();out=a.output.resolve();checkpoint=a.checkpoint.resolve()
    out.mkdir(parents=True,exist_ok=a.resume)
    plan=json.loads(a.plan.read_text())
    screen=json.loads((ROOT/plan['screen_config']).read_text())
    validation=settings_for([CONFIGS[0]],plan['validation_seed'],plan['validation_samples'],plan)
    planned_finals=[settings_for([CONFIGS[0]],seed,plan['final_samples'],plan) for seed in plan['final_seeds']]
    if len(planned_finals)!=2:raise ValueError('Protocol requires two independent final repeats')
    ranges=validate_noise_ranges([screen,validation,*planned_finals])
    checkpoint_hash=sha256(checkpoint);upstream=verify_source(ROOT/'vendor/official-jit')
    identity=dict(plan=plan,checkpoint_sha256=checkpoint_hash,source=source_identity(),upstream=upstream)
    previous=json.loads((out/'study.json').read_text()) if a.resume else None
    if previous and previous['identity']!=identity:raise ValueError('Study identity changed; start a new output directory')
    if previous and previous.get('selection_source'):
        if not a.selection:a.selection=Path(previous['selection_source'])
        if str(a.selection.resolve())!=previous['selection_source']:raise ValueError('Resume selection source differs')
    write_json(out/'study.json',dict(identity=identity,selection_source=str(a.selection.resolve()) if a.selection else None))
    write_json(out/'noise-seed-ranges.json',ranges)
    state=dict(status='running',completed=[],started=datetime.now(timezone.utc).isoformat())
    def save():write_json(out/'status.json',state)
    save()
    try:
        qualification_dir=out/('qualification' if not a.resume else datetime.now(timezone.utc).strftime('qualification-%Y%m%dT%H%M%SZ'))
        qualification=qualify(qualification_dir,checkpoint)
        env=qualification['environment']
        if a.resume:
            old=json.loads((out/'qualification/qualification.json').read_text())
            if not environments_match(old['environment'],env,old['probes'][0]['source'],identity['source']):
                raise ValueError('Environment changed; use a new attempt')
        def record_health(name,phase):
            health=qualify(out/f'{name}-after-{phase}',checkpoint,False)
            path=out/f'{name}-{phase}-worker.json'
            worker=json.loads(path.read_text());worker['gpu_health_after_stage']=health['status']
            worker['environment_match']=environments_match(env,health['environment'],identity['source'],health['probes'][0]['source']);write_json(path,worker)
            if not worker['environment_match']:raise ValueError('Environment changed during the study; next GPU stage blocked')
        def stage(name,settings):
            state['stage']=name;save();directory=out/name
            if directory.exists():
                if not a.resume:raise ValueError('Stage exists')
                manifest=json.loads((directory/'manifest.json').read_text())
                if manifest['settings']!=settings or manifest['checkpoint_sha256']!=checkpoint_hash or manifest.get('identity',{}).get('source')!=identity['source']:
                    raise ValueError('Stage identity mismatch')
                audit_run(directory,True,require_receipt=True)
                for phase in ['generation','fid']:
                    verify_stage_worker(out/f'{name}-{phase}-worker.json')
            else:
                cfg=out/f'{name}.json';write_json(cfg,settings)
                execute_worker([sys.executable,'-m','jit_pilot.run','--config',str(cfg),'--checkpoint',str(checkpoint),'--output',str(directory)],
                    out/f'{name}-generation.log',out/f'{name}-generation-worker.json',directory/'artifacts.json',
                    completion_key='files',completion_value=None,cwd=ROOT)
                audit_run(directory,require_receipt=True)
                record_health(name,'generation')
                execute_worker([sys.executable,'-m','jit_pilot.fid','--run',str(directory)],
                    out/f'{name}-fid.log',out/f'{name}-fid-worker.json',directory/'fid-artifacts.json',
                    completion_key='files',completion_value=None,cwd=ROOT)
                record_health(name,'fid')
                write_json(directory/'audit.json',audit_run(directory,True,require_receipt=True))
            state['completed'].append(name);save()
            import csv
            rows=list(csv.DictReader((directory/'summary.csv').open()))
            metrics=json.loads((directory/'fid_screen.json').read_text())['metrics']
            for row in rows:row['fid']=metrics[row['configuration']]['frechet_inception_distance']
            return rows
        if a.selection:
            decision=json.loads(a.selection.read_text())
            for name in ['uniform-screen','schedule-validation']:
                parent=a.selection.parent/name
                manifest=json.loads((parent/'manifest.json').read_text())
                if manifest['checkpoint_sha256']!=checkpoint_hash or manifest['upstream']!=upstream:
                    raise ValueError('Selection was evaluated on different checkpoint/upstream')
                verify_fid_report(json.loads((parent/'fid_screen.json').read_text()),manifest)
                audit_run(parent,True)
            if decision['final_seeds']!=plan['final_seeds'] or decision['samples_per_configuration_per_repeat']!=plan['final_samples']:
                raise ValueError('Frozen final seed/count plan differs')
            write_json(out/'selection-parent.json',dict(path=str(a.selection.resolve()),sha256=sha256(a.selection)))
        else:
            screen=json.loads((ROOT/plan['screen_config']).read_text());configs=resolve_settings(screen)
            rows=stage('uniform-screen',screen);ref=next(r for r in rows if r['configuration']=='heun_50')
            candidates=[r for r in rows if r['configuration']!='heun_50']
            eligible=[r for r in candidates if r['fid']<=plan['selection_fid_ratio']*ref['fid']]
            selected=min(eligible,key=lambda r:float(r['median_batch_ms'])) if eligible else min(candidates,key=lambda r:r['fid'])
            fixed=min((r for r in candidates if int(r['network_passes_per_image'])==plan['schedule_pass_budget']),key=lambda r:r['fid'])
            lookup={c.name:c for c in configs};solver=lookup[fixed['configuration']]
            schedules=[lookup['heun_50']]
            for power in plan['schedule_powers']:
                schedules.append(solver if power==1 else Configuration(f'{solver.name}_p{str(float(power)).replace(".","_")}',solver.method,solver.steps,power))
            validation=stage('schedule-validation',settings_for(schedules,plan['validation_seed'],plan['validation_samples'],plan))
            best=min((r for r in validation if r['configuration']!='heun_50'),key=lambda r:r['fid'])
            chosen=[lookup['heun_50'],lookup[selected['configuration']]]
            schedule_winner=next(c for c in schedules if c.name==best['configuration'])
            if schedule_winner.name not in {c.name for c in chosen}:chosen.append(schedule_winner)
            decision=dict(finalists=[asdict(c) for c in chosen],final_seeds=plan['final_seeds'],samples_per_configuration_per_repeat=plan['final_samples'],
                uniform_candidate=selected,schedule_validation_winner=best,frozen_at=datetime.now(timezone.utc).isoformat())
        selection=out/'selection.json'
        if selection.exists():
            if json.loads(selection.read_text())!=decision:raise ValueError('Frozen selection differs')
        else:write_json(selection,decision)
        finalists=[Configuration(**c) for c in decision['finalists']]
        final_settings=[settings_for(finalists,seed,plan['final_samples'],plan) for seed in plan['final_seeds']]
        screen=json.loads((ROOT/plan['screen_config']).read_text())
        validation=settings_for([CONFIGS[0]],plan['validation_seed'],plan['validation_samples'],plan)
        write_json(out/'noise-seed-ranges.json',validate_noise_ranges([screen,validation,*final_settings]))
        if a.select_only:state['status']='selection_frozen';save();return
        for repeat,settings in enumerate(final_settings,1):stage(f'final-{repeat}',settings)
        state.update(status='complete',finished=datetime.now(timezone.utc).isoformat());save()
    except BaseException as exc:
        status='interrupted' if isinstance(exc,KeyboardInterrupt) else 'blocked' if 'Worker' in type(exc).__name__ else 'failed'
        state.update(status=status,error=repr(exc));save();raise

if __name__=='__main__':main()
