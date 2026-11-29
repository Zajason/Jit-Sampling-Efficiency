"""Independent validation of generated datasets, timing evidence and FID provenance."""
from collections import Counter
import csv
import json
import math
import numpy as np
from pathlib import Path
from PIL import Image
from .accounting import expected_network_passes
from .config import resolve_settings
from .provenance import ROOT, sha256, verify_receipt


def finite(value,name,positive=False):
    try:number=float(value)
    except (ValueError,TypeError) as exc:raise ValueError(f'Invalid {name}') from exc
    if not math.isfinite(number) or (positive and number<=0):raise ValueError(f'Invalid {name}')
    return number


def verify_stats(path):
    expected=json.loads((ROOT/'configs/upstream.json').read_text())['files']['fid_stats/jit_in256_stats.npz']
    if sha256(path)!=expected:raise ValueError('FID statistics checksum differs from pinned official statistics')
    return expected


def verify_fid_report(report,manifest):
    lock=json.loads((ROOT/'configs/fid-upstream.json').read_text())
    stats=json.loads((ROOT/'configs/upstream.json').read_text())['files']['fid_stats/jit_in256_stats.npz']
    if report.get('stats_sha256')!=stats or report.get('evaluator_source',{}).get('vcs_info',{}).get('commit_id')!=lock['revision']:
        raise ValueError('Unverified FID evaluator or statistics')
    if report.get('sample_count_per_configuration')!=manifest['settings']['samples']:
        raise ValueError('FID sample count differs')
    if set(report.get('metrics',{}))!=set(manifest['settings']['configurations']):
        raise ValueError('FID configuration set differs')
    for values in report['metrics'].values():
        for key,value in values.items():finite(value,key)
        if 'frechet_inception_distance' not in values:raise ValueError('Missing FID')
        if values['frechet_inception_distance']<0:raise ValueError('Negative FID')
    return report


def audit_run(directory, require_fid=False, check_images=True, require_receipt=False):
    root=Path(directory);manifest=json.loads((root/'manifest.json').read_text())
    if manifest.get('status')!='complete':raise ValueError('Generation is not complete')
    settings=manifest['settings'];configs=resolve_settings(settings);count=settings['samples']
    pairs=json.loads((root/'pairs.json').read_text())
    if len(pairs)!=count or [p.get('id') for p in pairs]!=list(range(count)):
        raise ValueError('Pair IDs/count differ')
    for pair in pairs:
        if type(pair.get('label')) is not int or not 0<=pair['label']<1000 or pair.get('noise_seed')!=settings['seed']+pair['id']:
            raise ValueError('Invalid class or noise assignment')
    from .run import labels_for
    if [p['label'] for p in pairs]!=labels_for(count,settings['seed']):
        raise ValueError('Class assignment differs from recorded seed')
    if count%1000==0:
        labels=Counter(p['label'] for p in pairs)
        if len(labels)!=1000 or set(labels.values())!={count//1000}:raise ValueError('Unbalanced class labels')
    rows=list(csv.DictReader((root/'summary.csv').open()))
    if len(rows)!=len(configs) or {r['configuration'] for r in rows}!={c.name for c in configs}:
        raise ValueError('Summary configuration set differs')
    timings=json.loads((root/'timings.json').read_text())
    orders=timings.get('orders',[])
    if len(orders)!=settings['repeats'] or any(sorted(o)!=sorted(c.name for c in configs) for o in orders):
        raise ValueError('Invalid timing orders')
    import statistics
    for config in configs:
        row=next(r for r in rows if r['configuration']==config.name)
        expected=expected_network_passes(config.method,config.steps)
        if int(row['network_passes_per_image'])!=expected or int(row['guided_velocity_evaluations'])!=expected//2:
            raise ValueError('Wrong evaluation accounting')
        if 'actual_forward_calls_per_batch' in row and int(row['actual_forward_calls_per_batch'])!=expected:
            raise ValueError('Wrong actual forward count')
        if int(row['steps'])!=config.steps or int(row['batch_size'])!=settings['batch_size'] or float(row.get('schedule_power',1))!=config.schedule_power:
            raise ValueError('Summary settings differ')
        values=timings['batch_ms'][config.name];peaks=timings['peak_allocated_bytes'][config.name]
        if len(values)!=settings['repeats'] or len(peaks)!=len(values):raise ValueError('Timing repetition count differs')
        for value in values+peaks:finite(value,'timing/memory',True)
        median=statistics.median(values)
        if not math.isclose(float(row['median_batch_ms']),median,rel_tol=1e-10) or not math.isclose(float(row['amortized_ms_per_image']),median/settings['batch_size'],rel_tol=1e-10):
            raise ValueError('Summary timing does not match repetitions')
        for key,fraction in [('batch_ms_p25',.25),('batch_ms_p75',.75)]:
            if key in row and not math.isclose(float(row[key]),float(np.quantile(values,fraction)),rel_tol=1e-10):
                raise ValueError('Summary timing quartile differs from repetitions')
        if 'peak_allocated_gib' in row and not math.isclose(float(row['peak_allocated_gib']),max(peaks)/1024**3,rel_tol=1e-10):
            raise ValueError('Summary peak memory differs from repetitions')
        reference_median=statistics.median(timings['batch_ms']['heun_50'])
        if not math.isclose(float(row['speedup_vs_heun_50']),reference_median/median,rel_tol=1e-10):
            raise ValueError('Summary speedup differs from timing evidence')
        files=sorted((root/'samples'/config.name).glob('*.png'))
        if [p.name for p in files]!=[f'{i:06d}.png' for i in range(count)]:raise ValueError('Image IDs/count differ')
        if check_images:
            for path in files:
                with Image.open(path) as image:
                    if image.size!=(256,256) or image.mode!='RGB':raise ValueError(f'Invalid image shape/mode: {path}')
                    image.verify()
    if require_receipt or (root/'artifacts.json').exists():verify_receipt(root)
    if require_fid:
        verify_fid_report(json.loads((root/'fid_screen.json').read_text()),manifest)
        if require_receipt or (root/'fid-artifacts.json').exists():verify_receipt(root,'fid-artifacts.json')
    return dict(status='verified',configurations=len(configs),images=count*len(configs),
                checkpoint_sha256=manifest['checkpoint_sha256'],fid_verified=require_fid,
                artifacts_verified=True,worker_exit='not_inferred_from_artifacts')
