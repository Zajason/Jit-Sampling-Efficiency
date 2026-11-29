"""Official Euler/Heun steps with explicit AB2 and fixed schedule additions."""
from dataclasses import dataclass
import re
import torch
from .accounting import expected_network_passes
from .schedules import validate_schedule, time_grid

@dataclass(frozen=True)
class Configuration:
    name: str
    method: str
    steps: int
    schedule_power: float = 1.0

    def __post_init__(self):
        if not isinstance(self.name,str) or not re.fullmatch(r'[a-z0-9][a-z0-9_.]*',self.name):
            raise ValueError('Configuration name must be a safe path component')
        expected_network_passes(self.method,self.steps)
        validate_schedule(self.steps,self.schedule_power)

CONFIGS = tuple(Configuration(f"{method}_{steps}", method, steps)
                for method, steps in [("heun",50),("heun",25),("euler",50),
                                      ("euler",25),("ab2",50),("ab2",25)])

def ab2_update(z, velocity, previous, step, previous_step):
    """Variable-step AB2; first update is Euler."""
    if previous is None:
        return z + step * velocity
    ratio = step / previous_step
    return z + step * ((1 + ratio / 2) * velocity - ratio / 2 * previous)

@torch.no_grad()
def sample(model, noise, labels, config):
    # Same uniform grid, state dtype and endpoint convention as Denoiser.generate.
    z = noise.clone()
    times = time_grid(config.steps, config.schedule_power, z.device)
    times = times.view(-1, *([1] * z.ndim)).expand(-1, len(labels), -1, -1, -1)
    previous = previous_step = None
    for i in range(config.steps):
        t, next_t = times[i], times[i+1]
        if config.method == "heun" and i < config.steps - 1:
            z = model._heun_step(z, t, next_t, labels)
        elif config.method in {"heun", "euler"}:
            z = model._euler_step(z, t, next_t, labels)
        elif config.method == "ab2":
            step = next_t - t
            velocity = model._forward_sample(z, t, labels)
            z = ab2_update(z, velocity, previous, step, previous_step)
            previous, previous_step = velocity, step
        else:
            raise ValueError(config.method)
    return z
