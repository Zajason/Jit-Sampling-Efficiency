"""Fixed time grids. Uniform construction preserves the official sampler grid."""
import math
import numbers
import torch
from .accounting import positive_integer


def validate_schedule(steps, power):
    positive_integer(steps, 'steps')
    if isinstance(power, bool) or not isinstance(power, numbers.Real) or not math.isfinite(power) or power <= 0:
        raise ValueError('Schedule power must be finite and positive')
    # Validate representability before expensive work. GPU construction remains
    # inside the sampler timing boundary, just as in the original pilot.
    grid = torch.linspace(0., 1., steps + 1).pow(power)
    if not torch.all(grid[1:] > grid[:-1]):
        raise ValueError('Schedule is not strictly increasing in float32')


def time_grid(steps, power=1.0, device=None):
    times = torch.linspace(0., 1., steps + 1, device=device)
    return times if power == 1.0 else times.pow(power)
