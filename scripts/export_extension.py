"""Audit and publish a new compact extension snapshot; never infer pending FID."""
import argparse
import csv
import json
from pathlib import Path
import shutil
import statistics

from jit_pilot.analysis import load_results
from jit_pilot.audit import audit_run
from jit_pilot.extension import build_stages, summarize_stages
from jit_pilot.lifecycle import verify_stage_worker
from jit_pilot.provenance import ROOT, sha256, verify_receipt, write_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--allow-partial', action='store_true')
    args = parser.parse_args()
    study = args.study.resolve()
    record = json.loads((study/'study.json').read_text())
    plan = record['identity']['plan']
    selection = ROOT/plan['selection']
    if sha256(selection) != plan['selection_sha256']:
        raise ValueError('Frozen selection checksum differs')
    stages, _ = build_stages(plan, json.loads(selection.read_text()))
    if stages != record['stages']:
        raise ValueError('Saved extension stages differ from the frozen design')
    status = json.loads((study/'status.json').read_text())
    completed = status['completed']
    if len(set(completed)) != len(completed) or completed != [s['name'] for s in stages][:len(completed)]:
        raise ValueError('Completed extension stages are not the planned prefix')
    if not args.allow_partial and (status['status'] != 'complete' or len(completed) != len(stages)):
        raise ValueError('Extension is incomplete; use --allow-partial for an explicitly pending snapshot')
    if not completed:
        raise ValueError('No completed audited stage to export')
    reports, rows = {}, {}
    for stage in stages[:len(completed)]:
        name = stage['name']; directory = study/name
        manifest = json.loads((directory/'manifest.json').read_text())
        if manifest['settings'] != stage['settings'] or manifest['checkpoint_sha256'] != record['identity']['checkpoint_sha256'] or manifest['identity']['source'] != record['identity']['source'] or manifest['upstream'] != record['identity']['upstream']:
            raise ValueError('Archived stage source, checkpoint, upstream or settings differ')
        for phase in ['generation', 'fid']:
            verify_stage_worker(study/f'{name}-{phase}-worker.json')
        reports[name] = audit_run(directory, True, require_receipt=True)
        rows[name] = load_results(directory)
    summary = summarize_stages(rows, stages)
    args.output.mkdir(parents=True, exist_ok=False)
    for name in completed:
        dest = args.output/name; dest.mkdir()
        for filename in ['manifest.json', 'summary.csv', 'timings.json', 'pairs.json', 'report.md',
                         'paired_grid.png', 'fid_screen.json', 'fid-artifacts.json', 'artifacts.json', 'audit.json']:
            source = study/name/filename
            if source.exists():
                shutil.copy2(source, dest/filename)
    for path in study.iterdir():
        if path.is_file() and path.suffix == '.json':
            if path.name == 'status.json':
                write_json(args.output/path.name, status)
                continue
            # Do not publish transient receipts for a pending stage as accepted evidence.
            if path.name.endswith('-worker.json') and not any(path.name.startswith(name+'-') for name in completed):
                continue
            shutil.copy2(path, args.output/path.name)
        elif path.is_dir() and (path.name.startswith('qualification') or any(path.name.startswith(name+'-after-') for name in completed)):
            shutil.copytree(path, args.output/path.name)
    write_json(args.output/'extension-summary.json', summary)
    fields = list(summary['measurements'][0])
    with (args.output/'measurements.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields); writer.writeheader(); writer.writerows(summary['measurements'])
    lines = ['# Larger-sample replication and guidance extension', '',
        f"Completed {len(completed)} of {len(stages)} predeclared stages. Pending: {', '.join(summary['pending']) or 'none'}.", '',
        'The original study and presentation remain unchanged. See `docs/extension-protocol.md` for the design.', '',
        '| Stage | CFG | Images/config | Method | Sampler ms/image | Speedup | FID | FID/reference | Observed target |',
        '|---|---:|---:|---|---:|---:|---:|---:|---|']
    for row in summary['measurements']:
        lines.append(f"| {row['stage']} | {row['cfg']:g} | {row['samples']:,} | {row['configuration']} | {float(row['amortized_ms_per_image']):.3f} | {row['measured_speedup']:.3f}x | {row['fid']:.5f} | {row['fid_ratio']:.5f} | {row['observed_target_met']} |")
    lines += ['', 'The reference cannot meet an acceleration target relative to itself. Guidance rows are exploratory single-repeat checks.', '',
        '## Primary repeat variation', '']
    for row in summary['primary']:
        sd = f"{row['fid_sd']:.5f}" if row['fid_sd'] is not None else 'not estimated from one repeat'
        lines.append(f"- {row['configuration']}: FIDs {row['fid_per_repeat']}; mean {row['fid_mean']:.5f}; sample SD {sd}; ratios {row['fid_ratio_per_repeat']}; speedups {row['speedup_per_repeat']}.")
    lines += ['', 'Sampler times are synchronized batch-4 amortized costs, excluding warm-up, loading, RNG/transfers, image saving, metrics and cleanup. GPU feature extraction and CPU FID matrix calculations are outside that boundary.', '',
        summary['uncertainty'], 'Compare FID only within equal-count stages; counts of 2,000, 5,000 and 10,000 have different finite-sample biases. Three repeats do not establish population-level quality, another-model generalization or an optimal guidance value.', '',
        'All accepted generation/metric workers exited cleanly and passed separate CUDA-health checks. Raw sample PNGs remain in the original local study; per-run receipts refer to those full original inventories. `archive.json` verifies the compact published payload independently.']
    (args.output/'README.md').write_text('\n'.join(lines)+'\n')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    colors = {'heun_50': '#334155', 'euler_25': '#c47731', 'ab2_25': '#237967'}
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), constrained_layout=True)
    for row in summary['primary']:
        times = row['amortized_ms_per_image_per_repeat']
        axes[0].errorbar(statistics.mean(times), row['fid_mean'],
            xerr=statistics.stdev(times) if len(times)>1 else None, yerr=row['fid_sd'],
            marker='o', capsize=4, color=colors[row['configuration']], label=row['configuration'])
    axes[0].set(xlabel='Mean amortized sampler ms/image (batch 4)', ylabel='FID (10,000 images/repeat)',
                title=f"Primary: {len(completed[:3])} completed repeat(s)")
    axes[0].legend(); axes[0].grid(alpha=.2)
    exploratory = [r for r in summary['measurements'] if r['kind'] == 'exploratory']
    for name in colors:
        points = sorted((r for r in exploratory if r['configuration'] == name), key=lambda r: r['cfg'])
        if points:
            axes[1].plot([r['cfg'] for r in points], [r['fid_ratio'] for r in points], 'o-', color=colors[name], label=name)
    axes[1].axhline(1.10, linestyle='--', color='#a33', label='Observed FID-ratio limit')
    axes[1].set(xlabel='CFG (paired noise and labels)', ylabel='FID / same-condition Heun FID',
                title='Exploratory guidance checks: 2,000 images each', xticks=[1, 5])
    if not exploratory:
        axes[1].text(.5, .5, 'Pending — no guidance result yet', ha='center', transform=axes[1].transAxes)
    axes[1].legend(); axes[1].grid(alpha=.2)
    fig.suptitle('JiT extension · primary error bars are repeat SD, not confidence intervals')
    for suffix in ['png', 'svg', 'pdf']:
        fig.savefig(args.output/f'extension-quality-latency.{suffix}', dpi=180)
    plt.close(fig)
    write_json(args.output/'archive.json', dict(status='complete' if not summary['pending'] else 'partial-explicitly-pending',
        runs=reports, files={str(p.relative_to(args.output)):sha256(p) for p in sorted(args.output.rglob('*')) if p.is_file()},
        note='Compact evidence only; raw sample PNGs remain in original run directories.'))
    verify_receipt(args.output, 'archive.json')
    print(args.output, flush=True)


if __name__ == '__main__':
    main()
