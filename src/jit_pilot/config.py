"""Validate complete run settings before loading a checkpoint or initializing CUDA."""
import json
import math
import numbers
from pathlib import Path
from .accounting import positive_integer
from .samplers import CONFIGS, Configuration

FIXED_SETTINGS = dict(model='JiT-B/16', image_size=256, ema='model_ema1',
                      cfg_interval=[0.1, 1.0], t_eps=0.05, noise_scale=1.0,
                      compile=False, tf32=False, reference='heun_50')


def resolve_settings(settings):
    if not isinstance(settings, dict):raise ValueError('Configuration must be a JSON object')
    for name in ['samples', 'batch_size', 'warmup', 'repeats']:
        positive_integer(settings.get(name), name)
    if settings['samples'] < settings['batch_size'] or settings['repeats'] < 3:
        raise ValueError('Require samples >= batch_size and repeats >= 3')
    seed = settings.get('seed')
    if type(seed) is not int or seed < 0 or seed + settings['samples'] > 2**63:
        raise ValueError('Invalid noise seed range')
    cfg = settings.get('cfg')
    if isinstance(cfg, bool) or not isinstance(cfg, numbers.Real) or not math.isfinite(cfg) or cfg < 0:
        raise ValueError('cfg must be finite and nonnegative')
    if settings.get('precision') not in {'bf16', 'fp32'}:raise ValueError('Invalid precision')
    for key, value in FIXED_SETTINGS.items():
        if key in settings and settings[key] != value:raise ValueError(f'Unsupported change to fixed setting {key}')
    lookup = {c.name:c for c in CONFIGS}
    additional = settings.get('additional_configurations', [])
    if not isinstance(additional, list):raise ValueError('additional_configurations must be a list')
    for item in additional:
        if not isinstance(item, dict):raise ValueError('Invalid additional configuration')
        try:config = Configuration(**item)
        except TypeError as exc:raise ValueError(f'Invalid additional configuration: {exc}') from exc
        if config.name in lookup:raise ValueError(f'Duplicate configuration: {config.name}')
        lookup[config.name] = config
    names = settings.get('configurations')
    if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
        raise ValueError('configurations must be a list of names')
    if len(set(names)) != len(names) or 'heun_50' not in names:
        raise ValueError('Configurations must be distinct and include heun_50')
    if any(name not in lookup for name in names):raise ValueError('Unknown configuration')
    return [lookup[name] for name in names]


def load_settings(path):
    settings = json.loads(Path(path).read_text())
    return settings, resolve_settings(settings)


def validate_noise_ranges(runs):
    ranges=[]
    for settings in runs:
        resolve_settings(settings)
        start = settings['seed']; end = start + settings['samples'] - 1
        if any(max(start,a) <= min(end,b) for a,b in ranges):
            raise ValueError('Noise seed ranges overlap')
        ranges.append((start,end))
    return ranges
