"""Fixed time grids. Uniform construction preserves the official sampler grid."""
import math
import numbers
import torch
from .accounting import positive_integer


def validate_schedule(steps, power, anchor=0.0):
    positive_integer(steps, 'steps')
    if isinstance(power, bool) or not isinstance(power, numbers.Real) or not math.isfinite(power) or power <= 0:
        raise ValueError('Schedule power must be finite and positive')
    if isinstance(anchor, bool) or not isinstance(anchor, numbers.Real) or not math.isfinite(anchor) or not 0 <= anchor < 1:
        raise ValueError('Grid anchor must be 0 (none) or a time in (0, 1)')
    if anchor and steps < 2:
        raise ValueError('An anchored grid needs at least two steps')
    # Validate representability before expensive work. GPU construction remains
    # inside the sampler timing boundary, just as in the original pilot.
    grid = time_grid(steps, power, anchor=anchor)
    if not torch.all(grid[1:] > grid[:-1]):
        raise ValueError('Schedule is not strictly increasing in float32')


def time_grid(steps, power=1.0, device=None, anchor=0.0):
    """t = u**power on a uniform u grid. With anchor > 0 the interior node
    nearest to the anchor is moved onto it exactly, so the
    grid has a node at the guidance-interval boundary, as the official 50-step
    grid does at t = 0.1. anchor = 0 leaves the grid untouched."""
    times = torch.linspace(0., 1., steps + 1, device=device)
    if power != 1.0:
        times = times.pow(power)
    if anchor:
        interior = times[1:-1]
        index = int(torch.argmin((interior - anchor).abs())) + 1
        times = times.clone()
        times[index] = anchor
    return times
