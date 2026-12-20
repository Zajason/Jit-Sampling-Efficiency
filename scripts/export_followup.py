"""Audit and export a new compact December follow-up evidence snapshot."""
import argparse
import csv
import json
from pathlib import Path
import shutil
from jit_pilot.analysis import load_results
from jit_pilot.audit import audit_run
from jit_pilot.followup import load_followup, summarize_followup, verify_followup_stage
from jit_pilot.lifecycle import verify_stage_worker
from jit_pilot.provenance import sha256, verify_receipt, write_json


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--study',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--allow-partial',action='store_true');a=p.parse_args()
    study=a.study.resolve();record=json.loads((study/'study.json').read_text());plan,_=load_followup()
    if record['identity']['plan']!=plan or record['stages']!=plan['stages']:raise ValueError('Frozen design differs')
    stages=plan['stages'];state=json.loads((study/'status.json').read_text());completed=state['completed']
    if completed!=[s['name'] for s in stages][:len(completed)] or not completed:raise ValueError('Invalid completed stage prefix')
    if not a.allow_partial and (state['status']!='complete' or len(completed)!=3):raise ValueError('Follow-up incomplete; use --allow-partial for a pending snapshot')
    rows={};audits={}
    for stage in stages[:len(completed)]:
        name=stage['name'];directory=study/name;verify_followup_stage(directory,stage,record['identity'])
        for phase in ['generation','fid']:verify_stage_worker(study/f'{name}-{phase}-worker.json')
        audits[name]=audit_run(directory,True,require_receipt=True);rows[name]=load_results(directory)
    summary=summarize_followup(rows,stages)
    probe=json.loads((study/'qualification/new-methods/probe.json').read_text())
    verify_stage_worker(study/'qualification/new-methods/worker.json')
    if probe['source']!=record['identity']['source'] or probe['timed'] is not False:raise ValueError('Qualification source differs')
    for row in summary['measurements']:
        info=probe['configurations'][row['configuration']]
        row['evaluations_at_or_below_guidance_lower']=info['evaluations_at_or_below_guidance_lower']
        row['guidance_active_evaluations']=info['guidance_active_evaluations']
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    for name in completed:
        dest=out/name;dest.mkdir()
        for file in ['manifest.json','summary.csv','timings.json','pairs.json','report.md','paired_grid.png','fid_screen.json','fid-artifacts.json','artifacts.json','audit.json']:
            shutil.copy2(study/name/file,dest/file)
    for path in study.iterdir():
        if path.is_file() and (path.name in ['study.json','status.json','noise-seed-ranges.json','declared-protocol.md'] or any(path.name.startswith(name+'-') or path.name==name+'.json' for name in completed)):
            shutil.copy2(path,out/path.name)
        elif path.is_dir() and (path.name.startswith('qualification') or any(path.name.startswith(name+'-after-') for name in completed)):
            shutil.copytree(path,out/path.name)
    write_json(out/'followup-summary.json',summary)
    with (out/'measurements.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(summary['measurements'][0]));writer.writeheader();writer.writerows(summary['measurements'])
    lines=['# December follow-up evidence','',f"Accepted {len(completed)}/3 stages. Pending: {', '.join(summary['pending']) or 'none'}.",'',
        '| Stage | Configuration | Images | ms/image | Speedup | FID | FID/reference | Target | Evaluations ≤ guidance start |',
        '|---|---|---:|---:|---:|---:|---:|---|---:|']
    for r in summary['measurements']:
        lines.append(f"| {r['stage']} | {r['configuration']} | {r['samples']} | {float(r['amortized_ms_per_image']):.3f} | {r['measured_speedup']:.3f}x | {r['fid']:.5f} | {r['fid_ratio']:.5f} | {r['observed_target_met']} | {r['evaluations_at_or_below_guidance_lower']}/{r['guided_velocity_evaluations']} |")
    lines+=['','## Fixed decision rules','', '```json',json.dumps(summary['decisions'],indent=2),'```','',summary['uncertainty'],'',
        'Each stage has its own paired Heun reference. Primary comparison uses 10,000 images; budget screening uses 2,000; schedule validation uses 5,000. Do not compare raw FIDs across unequal counts.',
        'The one-sided protocol tie label is not proof of equivalence; the signed FID difference is retained. The reference cannot meet an acceleration target relative to itself.',
        'Sampler time is synchronized, amortized batch-4 time after warm-up; excludes loading, RNG/transfers, hooks, saving, metrics and shutdown. It includes production grid construction and DPM coefficient setup. FID GPU feature extraction and CPU covariance math are outside timing.',
        'Grid/evaluation profiles come from untimed real-checkpoint CUDA qualification, not analytic substitutes. AB2h comparisons hold cost fixed while changing interval count. Powered anchored grids also change the power. Anchoring does not remove all guidance effects.',
        'DPM++ is the declared JiT-path data-prediction adaptation, with endpoint first-order fallbacks and an unclamped denominator; it is not official-JiT parity. Official Euler/Heun files are unchanged.',
        'All accepted generation/FID workers exited cleanly and passed separate post-exit CUDA checks. Full raw PNGs and checkpoint remain on the research disk. Compact selected grids and receipts are published here.']
    (out/'README.md').write_text('\n'.join(lines)+'\n')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(3,2,figsize=(15,12),constrained_layout=True)
    for pair,stage in zip(axes,stages):
        ax,ratio_ax=pair
        measured=[r for r in summary['measurements'] if r['stage']==stage['name']]
        if not measured:
            ax.text(.5,.5,'Pending',ha='center',transform=ax.transAxes)
            ratio_ax.text(.5,.5,'Pending',ha='center',transform=ratio_ax.transAxes)
        colors=[plt.get_cmap('tab20')(i) for i in range(len(measured))]
        for r,color in zip(measured,colors):
            ax.scatter(float(r['amortized_ms_per_image']),r['fid'],s=40,color=color,edgecolor='#333',linewidth=.4)
        ax.set(title=stage['name']+f" · N={stage['settings']['samples']:,}",xlabel='Sampler ms/image, batch 4',ylabel='FID');ax.grid(alpha=.2)
        if measured:
            ratio_ax.barh([r['configuration'] for r in measured],[r['fid_ratio'] for r in measured],color=colors)
            ratio_ax.invert_yaxis()
        ratio_ax.axvline(1.10,linestyle='--',color='#a33',label='Observed quality-ratio limit')
        ratio_ax.set(xlabel='FID / same-stage Heun FID',title='Colors identify the same methods in the frontier')
        ratio_ax.tick_params(axis='y',labelsize=8);ratio_ax.legend(fontsize=8);ratio_ax.grid(axis='x',alpha=.2)
    fig.suptitle('December follow-up · separate equal-count comparisons · single repeats')
    for suffix in ['png','svg','pdf']:fig.savefig(out/f'followup-frontiers.{suffix}',dpi=180)
    plt.close(fig)
    write_json(out/'archive.json',dict(status='complete' if not summary['pending'] else 'partial-explicitly-pending',runs=audits,
        files={str(p.relative_to(out)):sha256(p) for p in sorted(out.rglob('*')) if p.is_file()}))
    verify_receipt(out,'archive.json');print(out,flush=True)


if __name__=='__main__':main()
