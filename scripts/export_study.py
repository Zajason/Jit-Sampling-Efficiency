"""Export verified metadata and measured figures; safely handle unfinished repeats."""
import argparse
import csv
import json
from pathlib import Path
import statistics
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from jit_pilot.analysis import load_results,pareto,final_summary
from jit_pilot.provenance import write_json

COLORS={'heun':'#334155','euler':'#D97706','ab2':'#007F86'}
plt.rcParams.update({'font.size':15,'axes.spines.top':False,'axes.spines.right':False,'figure.facecolor':'white'})

def save(fig,out,name):
    fig.tight_layout()
    for ext in ['png','svg','pdf']:fig.savefig(out/f'{name}.{ext}',dpi=180,bbox_inches='tight')
    plt.close(fig)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--study',type=Path,required=True)
    p.add_argument('--pilot',type=Path);p.add_argument('--screen-study',type=Path)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    lines=['# Measured JiT experiment results','','Actual pretrained JiT outputs; no training.','',
        'Synchronized sampler timing excludes loading, RNG/transfers, warm-up, instrumentation, saving, metrics and cleanup. Per-image latency is amortized batch time. Paired distances measure agreement, not image quality.','']
    if a.pilot:
        pilot=load_results(a.pilot);fig,axs=plt.subplots(1,2,figsize=(15,6))
        metric='paired_lpips_alex' if all(r.get('paired_lpips_alex') not in [None,''] for r in pilot) else 'paired_pixel_rmse_0_1'
        for ax,key,title in [(axs[0],'amortized_ms_per_image','Measured sampler ms/image'),(axs[1],metric,'Agreement with generated reference')]:
            ax.barh([r['configuration'] for r in pilot],[float(r[key]) for r in pilot],color=[COLORS[r['configuration'].split('_')[0]] for r in pilot]);ax.invert_yaxis();ax.set_title(title)
        fig.suptitle(f"{pilot[0]['samples']} paired images per configuration");save(fig,a.output,'pilot-latency-agreement')
    stages={};pending=[]
    for stage in ['uniform-screen','schedule-validation','final-1','final-2']:
        root=(a.screen_study or a.study) if stage in ['uniform-screen','schedule-validation'] else a.study
        path=root/stage
        if not path.exists():pending.append(stage);continue
        manifest=json.loads((path/'manifest.json').read_text())
        if manifest.get('status')!='complete':pending.append(stage);continue
        stages[stage]=load_results(path)
        if any(r['fid'] is None for r in stages[stage]):pending.append(stage+' FID')
    rows=[r for group in stages.values() for r in group]
    if rows:
        with (a.output/'all-measurements.csv').open('w',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    for stage in ['uniform-screen','schedule-validation']:
        data=stages.get(stage,[])
        if not data or any(r['fid'] is None for r in data):continue
        fig,ax=plt.subplots(figsize=(13,7))
        for method in ['euler','heun','ab2']:
            group=sorted([r for r in data if r['configuration'].startswith(method+'_')],key=lambda r:float(r['amortized_ms_per_image']))
            if not group:continue
            ax.plot([float(r['amortized_ms_per_image']) for r in group],[r['fid'] for r in group],marker='o',linestyle='-' if stage=='uniform-screen' else 'none',label=method.upper(),color=COLORS[method])
            for r in group:
                if stage=='uniform-screen' and method!='ab2' and r['configuration']!='heun_50':continue
                label=r['network_passes_per_image']+' passes' if stage=='uniform-screen' else f"{method.upper()} {r['steps']} steps, p={float(r.get('schedule_power',1)):g}"
                offset=(-150,10) if r['configuration']=='heun_50' else (5,8)
                ax.annotate(label,(float(r['amortized_ms_per_image']),r['fid']),xytext=offset,textcoords='offset points',fontsize=10)
        frontier=sorted(pareto(data),key=lambda r:float(r['amortized_ms_per_image']))
        ax.plot([float(r['amortized_ms_per_image']) for r in frontier],[r['fid'] for r in frontier],color='#94A3B8',linestyle='--',label='Measured Pareto points')
        ax.set(xlabel=f"Amortized sampler ms/image (batch {data[0]['batch_size']})",ylabel=f"FID ↓ ({data[0]['samples']:,} images)",title=stage.replace('-',' ').title());ax.legend();ax.grid(alpha=.15)
        save(fig,a.output,stage+'-frontier')
    final=[r for name in ['final-1','final-2'] for r in stages.get(name,[])]
    summary=final_summary(final);write_json(a.output/'final-summary.json',summary)
    if summary:
        fig,ax=plt.subplots(figsize=(12,7))
        for r in summary:
            times=r['amortized_ms_per_image_per_repeat'];x=statistics.mean(times);y=r['fid_mean']
            ax.errorbar(x,y,xerr=statistics.stdev(times) if len(times)>1 else None,yerr=r['fid_sd'],fmt='o',capsize=6,color=COLORS[r['configuration'].split('_')[0]])
            ax.annotate(r['configuration'],(x,y),xytext=(8,10),textcoords='offset points')
            spread=f"SD {r['fid_sd']:.3f}" if r['fid_sd'] is not None else 'SD not estimated from one repeat'
            lines.append(f"- {r['configuration']}: FIDs {r['fid_per_repeat']} ({spread}); speedups {r['speedup_per_repeat']}; FID/reference ratios {r['fid_ratio_per_repeat']}; observed target met {r['observed_target_met_per_repeat']}.")
        count=summary[0]['samples_per_repeat'];repeats=min(r['repeats'] for r in summary)
        ax.set(xlabel=f"Mean amortized sampler ms/image (batch {final[0]['batch_size']})",ylabel=f'FID ↓ ({count:,} images per repeat)',title=f'Frozen finalists · {repeats} completed independent repeat(s)');ax.grid(alpha=.15)
        ax.text(.02,.02,'Error bars, where available: repeat SD, not confidence intervals',transform=ax.transAxes,fontsize=10)
        save(fig,a.output,'final-quality-latency')
    if pending:lines+=['','Pending: '+', '.join(pending)+'.']
    if not summary:lines+=['','Final FID evaluations are not available. No final quality conclusion is supported.']
    lines+=['','Finite-sample FID and descriptive variation do not establish a population-level 10% quality guarantee. Screening and validation use separate seeds; final selection is frozen before final generation.','']
    validation=stages.get('schedule-validation',[])
    if validation and all(r['fid'] is not None for r in validation):
        candidates=[r for r in validation if r['configuration']!='heun_50'];baseline=next(r for r in candidates if float(r.get('schedule_power',1))==1)
        best=min(candidates,key=lambda r:r['fid'])
        lines.append(f"Validation fixed solver {baseline['configuration']}: uniform FID {baseline['fid']:.3f}; lowest observed FID {best['fid']:.3f} ({best['configuration']}).")
    (a.output/'presentation-notes.md').write_text('\n'.join(lines)+'\n');print(a.output.resolve(),flush=True)

if __name__=='__main__':main()
