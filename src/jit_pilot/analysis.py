"""Pure result analysis; missing evaluations remain missing, not inferred successes."""
import csv
import json
import math
from pathlib import Path
import statistics
from .audit import verify_fid_report,finite


def load_results(directory):
    root=Path(directory);manifest=json.loads((root/'manifest.json').read_text())
    if manifest.get('status')!='complete':raise ValueError(f'Incomplete generation: {root}')
    settings=manifest['settings'];rows=list(csv.DictReader((root/'summary.csv').open()))
    if len(rows)!=len(settings['configurations']) or {r['configuration'] for r in rows}!=set(settings['configurations']):
        raise ValueError('Summary configuration set differs')
    report=json.loads((root/'fid_screen.json').read_text()) if (root/'fid_screen.json').exists() else None
    if report:verify_fid_report(report,manifest)
    for row in rows:
        for key in ['amortized_ms_per_image','median_batch_ms','speedup_vs_heun_50']:finite(row[key],key,True)
        row.update(run=root.name,seed=settings['seed'],samples=settings['samples'],fid=None)
        if report:row['fid']=report['metrics'][row['configuration']]['frechet_inception_distance']
    return rows


def pareto(rows):
    measured=[r for r in rows if r.get('fid') is not None]
    return [r for r in measured if not any(float(s['amortized_ms_per_image'])<=float(r['amortized_ms_per_image']) and s['fid']<=r['fid'] and (float(s['amortized_ms_per_image'])<float(r['amortized_ms_per_image']) or s['fid']<r['fid']) for s in measured)]


def final_summary(rows):
    # Include only complete metric sets; missing FID must not become a conclusion.
    references={r['run']:r for r in rows if r['configuration']=='heun_50' and r.get('fid') is not None}
    usable=[r for r in rows if r.get('fid') is not None and r['run'] in references]
    result=[]
    for name in dict.fromkeys(r['configuration'] for r in usable):
        group=[r for r in usable if r['configuration']==name]
        if len({r['seed'] for r in group})!=len(group):raise ValueError('Repeated final seed')
        if len({r['samples'] for r in group})!=1:raise ValueError('Final sample counts differ')
        fids=[];ratios=[];times=[];speedups=[]
        for row in group:
            ref=references[row['run']]
            if row['samples']!=ref['samples'] or row['seed']!=ref['seed']:raise ValueError('Unpaired final reference')
            reference_fid=finite(ref['fid'],'reference FID',True)
            fids.append(finite(row['fid'],'FID'));ratios.append(row['fid']/reference_fid)
            times.append(finite(row['amortized_ms_per_image'],'latency',True))
            speedups.append(float(ref['amortized_ms_per_image'])/times[-1])
        result.append(dict(configuration=name,repeats=len(group),samples_per_repeat=group[0]['samples'],
            seeds=[r['seed'] for r in group],fid_mean=statistics.mean(fids),
            fid_sd=statistics.stdev(fids) if len(fids)>1 else None,fid_per_repeat=fids,
            fid_ratio_per_repeat=ratios,amortized_ms_per_image_per_repeat=times,speedup_per_repeat=speedups,
            observed_target_met_per_repeat=[ratio<=1.1 and speed>=2 for ratio,speed in zip(ratios,speedups)]))
    return result
