"""Frozen follow-up design and descriptive analysis; no candidate selection."""
import json
import math
from pathlib import Path
import re

from .analysis import final_summary
from .config import resolve_settings, validate_noise_ranges
from .provenance import ROOT, sha256
from .samplers import Configuration


def build_stages(plan, selection):
    if plan.get('schema_version') != 1:
        raise ValueError('Unsupported extension schema')
    if plan.get('target_speedup') != 2.0 or plan.get('target_fid_ratio') != 1.10:
        raise ValueError('The frozen observed target must remain unchanged')
    configs = [Configuration(**item) for item in selection['finalists']]
    expected = [Configuration('heun_50', 'heun', 50),
                Configuration('euler_25', 'euler', 25), Configuration('ab2_25', 'ab2', 25)]
    if configs != expected:
        raise ValueError('Extension requires the exact frozen finalists')
    blocks = plan.get('blocks', [])
    if not isinstance(blocks, list) or not blocks:
        raise ValueError('Missing extension blocks')
    stages, representatives, names = [], [], set()
    for block in blocks:
        name = block.get('name')
        if not isinstance(name, str) or not re.fullmatch(r'[a-z][a-z0-9-]*', name) or name in names:
            raise ValueError('Block names must be distinct safe path components')
        names.add(name)
        kind = block.get('kind')
        values = block.get('cfg_values')
        if kind not in {'primary', 'exploratory'} or not isinstance(values, list) or not values:
            raise ValueError('Invalid block kind or guidance list')
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0 for v in values):
            raise ValueError('Guidance values must be finite nonnegative numbers')
        if len(set(values)) != len(values):
            raise ValueError('Duplicate guidance condition')
        if kind == 'primary' and values != [plan['primary_cfg']]:
            raise ValueError('Primary repeats must use the frozen primary guidance')
        if kind == 'exploratory' and plan['primary_cfg'] in values:
            raise ValueError('Exploratory guidance must differ from the primary condition')
        for cfg in values:
            settings = {k: plan[k] for k in ['batch_size', 'warmup', 'repeats', 'precision']}
            settings.update(description='Predeclared extension; no candidate selection',
                            samples=block['samples'], seed=block['seed'], cfg=cfg,
                            configurations=[c.name for c in configs])
            resolve_settings(settings)
            if settings['samples'] < 2000 or settings['samples'] % 1000:
                raise ValueError('Extension FID requires balanced counts >= 2000')
            token = format(cfg, 'g').replace('.', '-')
            stage_name = name if len(values) == 1 else f'{name}-cfg{token}'
            if not re.fullmatch(r'[a-z][a-z0-9-]*', stage_name):
                raise ValueError('Unsafe stage name')
            stages.append(dict(name=stage_name, block=name, kind=kind, cfg=cfg, settings=settings))
        representatives.append(settings)
    if len({s['name'] for s in stages}) != len(stages):
        raise ValueError('Stage names collide')
    primary = [s for s in stages if s['kind'] == 'primary']
    if len(primary) != 3 or {s['settings']['samples'] for s in primary} != {10000} or plan['primary_cfg'] != 3.0:
        raise ValueError('Protocol requires three 10000-image primary repeats at CFG 3')
    exploratory = [s for s in stages if s['kind'] == 'exploratory']
    if len(exploratory) != 2 or {s['cfg'] for s in exploratory} != {1.0, 5.0} or len({s['block'] for s in exploratory}) != 1 or {s['settings']['samples'] for s in exploratory} != {2000}:
        raise ValueError('Protocol requires paired 2000-image guidance checks at CFG 1 and 5')
    # One range per block: cross-guidance reuse within a block is intentional pairing.
    ranges = validate_noise_ranges(representatives)
    historical = plan.get('historical_seed_ranges')
    expected_history = [[20261105, 20263105], [20271106, 20273105],
                        [20281106, 20286105], [20291106, 20296105]]
    if historical != expected_history:
        raise ValueError('Historical seed exclusions differ from the completed study')
    for start, end in ranges:
        if any(max(start, a) <= min(end, b) for a, b in historical):
            raise ValueError('Extension noise range overlaps historical samples')
    return stages, [dict(block=b['name'], first=a, last=z, paired_guidance=b['cfg_values'])
                    for b, (a, z) in zip(blocks, ranges)]


def load_extension(path):
    plan = json.loads(Path(path).read_text())
    selection_path = (ROOT / plan['selection']).resolve()
    if not selection_path.is_relative_to(ROOT) or sha256(selection_path) != plan['selection_sha256']:
        raise ValueError('Frozen selection path or checksum differs')
    selection = json.loads(selection_path.read_text())
    stages, ranges = build_stages(plan, selection)
    return plan, stages, ranges


def summarize_stages(stage_rows, stages):
    """Only complete primary repeats enter the repeated-sample summary."""
    lookup = {s['name']: s for s in stages}
    if set(stage_rows) - set(lookup):
        raise ValueError('Unknown completed extension stage')
    primary, measurements = [], []
    for name, rows in stage_rows.items():
        stage = lookup[name]
        if len(rows) != 3 or {r['configuration'] for r in rows} != {'heun_50', 'euler_25', 'ab2_25'}:
            raise ValueError('Incomplete finalist comparison')
        if any(r.get('fid') is None for r in rows):
            raise ValueError('Completed extension stage is missing FID')
        for row in rows:
            if row['seed'] != stage['settings']['seed'] or row['samples'] != stage['settings']['samples']:
                raise ValueError('Extension measurement seed or count differs')
        final_summary(rows)  # Validate the paired reference and finite measurements.
        ref = next(r for r in rows if r['configuration'] == 'heun_50')
        for row in rows:
            record = dict(row, stage=name, block=stage['block'], kind=stage['kind'], cfg=stage['cfg'])
            ratio = float(row['fid']) / float(ref['fid'])
            speedup = float(ref['amortized_ms_per_image']) / float(row['amortized_ms_per_image'])
            record.update(fid_ratio=ratio, measured_speedup=speedup,
                          observed_target_met=ratio <= 1.10 and speedup >= 2.0)
            measurements.append(record)
        if stage['kind'] == 'primary':
            primary.extend(rows)
    return dict(primary=final_summary(primary), measurements=measurements,
                completed=list(stage_rows), pending=[s['name'] for s in stages if s['name'] not in stage_rows],
                uncertainty='Primary repeat SD is descriptive, not a confidence interval; exploratory conditions have one repeat each.')
