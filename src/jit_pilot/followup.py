"""Frozen December follow-up design and single-repeat, within-run analysis."""
from dataclasses import asdict
import json
from pathlib import Path
from .accounting import expected_network_passes
from .audit import finite
from .config import load_settings, validate_noise_ranges
from .provenance import ROOT, sha256

CHECKPOINT = '4ebcf24698748548d13bef1b4c3b26c72c6ec2bc633002b3f558697920cb2695'
PROTOCOL = '546d36ae0512b13e0fb7e699d3f10de5fe611e47e95bc20efdd3c96f7d4c2694'
DESIGN = (
    ('comparison', 'followup-dpmpp.json', 'ce2bcb65ed6345ad478f26aea8834507a896a2994f3389839b181c858f176ea1', 10000, 20381106),
    ('budget-screen', 'followup-dpmpp-budgets.json', '9884406a80c2e66a183d8d02bf911ce9c03aa9a477209894f3260428cae01bae', 2000, 20401106),
    ('schedule-validation', 'followup-schedule.json', '177ea207f2ef1d373ce23659168ff10181917f50e51d0200599d6cb894c308dd', 5000, 20421106),
)


def load_followup(root=ROOT):
    root = Path(root)
    if sha256(root/'docs/followup-protocol.md') != PROTOCOL:
        raise ValueError('Declared follow-up protocol changed')
    stages = []
    for name, file, checksum, samples, seed in DESIGN:
        path = root/'configs'/file
        if sha256(path) != checksum:
            raise ValueError('Declared follow-up config changed: '+file)
        settings, configs = load_settings(path)
        if settings['samples'] != samples or settings['seed'] != seed:
            raise ValueError('Follow-up count or seed changed')
        if any(settings[k] != v for k,v in dict(batch_size=4, warmup=2, repeats=7, precision='bf16', cfg=3.).items()):
            raise ValueError('Follow-up controls changed')
        if name != 'budget-screen' and any(expected_network_passes(c.method,c.steps)!=50 for c in configs[1:]):
            raise ValueError('Follow-up candidates must cost 50 passes')
        stages.append(dict(name=name, config='configs/'+file, config_sha256=checksum,
                           settings=settings, configurations=[asdict(c) for c in configs]))
    ranges = validate_noise_ranges([s['settings'] for s in stages])
    if min(a for a,b in ranges) <= 20363105:
        raise ValueError('Follow-up reuses a historical noise range')
    return dict(protocol_sha256=PROTOCOL, checkpoint_sha256=CHECKPOINT, stages=stages), ranges


def verify_followup_stage(directory, stage, identity):
    manifest = json.loads((Path(directory)/'manifest.json').read_text())
    if (manifest['settings'] != stage['settings'] or manifest['checkpoint_sha256'] != CHECKPOINT
            or manifest['upstream'] != identity['upstream'] or manifest['identity']['source'] != identity['source']
            or manifest['config_sha256'] != stage['config_sha256']
            or manifest['resolved_configurations'] != stage['configurations'] or manifest['git_diff']):
        raise ValueError('Follow-up stage identity differs')


def summarize_followup(stage_rows, stages):
    measurements = []
    for stage in stages:
        name = stage['name']
        if name not in stage_rows:
            continue
        rows = stage_rows[name]
        settings = stage['settings']
        if len(rows)!=len(settings['configurations']) or {r['configuration'] for r in rows}!=set(settings['configurations']):
            raise ValueError('Follow-up result set differs')
        ref = next(r for r in rows if r['configuration']=='heun_50')
        ref_fid = finite(ref['fid'], 'reference FID', True)
        ref_time = finite(ref['amortized_ms_per_image'], 'reference latency', True)
        for row in rows:
            if row['samples']!=settings['samples'] or row['seed']!=settings['seed']:
                raise ValueError('Follow-up counts/seeds differ')
            fid = finite(row['fid'], 'FID')
            if fid < 0:raise ValueError('Negative FID')
            ratio = fid/ref_fid
            speedup = ref_time/finite(row['amortized_ms_per_image'], 'latency', True)
            config = next(c for c in stage['configurations'] if c['name']==row['configuration'])
            measurements.append(dict(row, stage=name, kind='main-single-repeat' if name=='comparison' else 'screening-single-repeat',
                fid_ratio=ratio, measured_speedup=speedup, observed_target_met=ratio<=1.10 and speedup>=2,
                method=config['method'], anchor=config['anchor']))
    decisions = {}
    comparison = [r for r in measurements if r['stage']=='comparison']
    if comparison:
        fid = {r['configuration']:r['fid'] for r in comparison}
        delta = fid['ab2_25']-fid['dpmpp2m_25']
        decisions['dpmpp_vs_ab2'] = dict(ab2_minus_dpmpp_fid=delta, margin=0.1,
            dpmpp_beats_ab2=delta>0.1,
            declared_label='dpmpp-lower' if delta>0.1 else 'tied-by-protocol-rule',
            ab2_lower_by_more_than_margin=delta<-.1,
            warning='The protocol tie label is not a statistical equivalence test; report the signed difference.')
    schedules = [r for r in measurements if r['stage']=='schedule-validation']
    if schedules:
        baseline = next(r['fid'] for r in schedules if r['configuration']=='ab2h_24')
        decisions['schedules'] = [dict(configuration=r['configuration'], uniform_minus_grid_fid=baseline-r['fid'], margin=.2,
            outcome='helps' if baseline-r['fid']>.2 else 'worse' if baseline-r['fid']<-.2 else 'tied-within-margin')
            for r in schedules if r['method']=='ab2h' and r['configuration']!='ab2h_24']
    return dict(measurements=measurements, decisions=decisions, completed=list(stage_rows),
        pending=[s['name'] for s in stages if s['name'] not in stage_rows],
        uncertainty='Each stage has one noise repeat. No repeat SD or confidence interval; unequal-count stages are not pooled. No new finalist selection.')
