"""Official Euler/Heun steps with explicit AB2, AB2 with a Heun start-up step,
DPM-Solver++(2M) and fixed schedule additions.

Only Euler and Heun reproduce the official sampler. Every other method is an
identified addition and uses the official guided velocity (_forward_sample),
so guidance, the guidance interval and pass accounting are unchanged."""
from dataclasses import dataclass
import math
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
    anchor: float = 0.0  # 0 = no anchored grid node; see schedules.time_grid

    def __post_init__(self):
        if not isinstance(self.name,str) or not re.fullmatch(r'[a-z0-9][a-z0-9_.]*',self.name):
            raise ValueError('Configuration name must be a safe path component')
        expected_network_passes(self.method,self.steps)
        validate_schedule(self.steps,self.schedule_power,self.anchor)

CONFIGS = tuple(Configuration(f"{method}_{steps}", method, steps)
                for method, steps in [("heun",50),("heun",25),("euler",50),
                                      ("euler",25),("ab2",50),("ab2",25)])

def ab2_update(z, velocity, previous, step, previous_step):
    """Variable-step AB2; first update is Euler."""
    if previous is None:
        return z + step * velocity
    ratio = step / previous_step
    return z + step * ((1 + ratio / 2) * velocity - ratio / 2 * previous)

def dpmpp2m_coefficients(grid):
    """Per-step (a, b, c0, c1) for DPM-Solver++(2M) on the JiT path
    z_t = t*x + (1 - t)*noise, i.e. alpha_t = t, sigma_t = 1 - t and
    lambda_t = log(t / (1 - t)). The data-prediction update simplifies to
        z_next = a*z + b*D,  a = (1-t_next)/(1-t),  b = (t_next-t)/(1-t),
        D = c0*x_hat_n + c1*x_hat_(n-1).
    D is first order (D = x_hat_n) on the first step, on the step after a
    t = 0 node (its lambda step is infinite) and on the final step to t = 1
    (lower-order final step, as in the reference implementation)."""
    grid = [float(t) for t in grid]
    lam = [-math.inf if t <= 0 else (math.inf if t >= 1 else math.log(t / (1 - t))) for t in grid]
    out = []
    for n in range(len(grid) - 1):
        t, t_next = grid[n], grid[n + 1]
        a = (1 - t_next) / (1 - t)
        b = (t_next - t) / (1 - t)
        h = lam[n + 1] - lam[n]
        h_prev = lam[n] - lam[n - 1] if n else math.inf
        if math.isinf(h) or math.isinf(h_prev):
            c0, c1 = 1.0, 0.0
        else:
            r = h_prev / h
            c0, c1 = 1 + 1 / (2 * r), -1 / (2 * r)
        out.append((a, b, c0, c1))
    return out


def predicted_image(model, z, t, labels):
    """Guided x-prediction recovered from the official guided velocity.
    v = (x_hat - z) / max(1 - t, t_eps) holds for both branches, and guidance
    is linear, so this equals x_u + w(t)(x_c - x_u) up to rounding."""
    velocity = model._forward_sample(z, t, labels)
    return z + (1.0 - t).clamp_min(model.t_eps) * velocity


@torch.no_grad()
def sample(model, noise, labels, config):
    # Same uniform grid, state dtype and endpoint convention as Denoiser.generate.
    z = noise.clone()
    grid = time_grid(config.steps, config.schedule_power, z.device, anchor=config.anchor)
    if config.method == "dpmpp2m":
        coefficients = dpmpp2m_coefficients(grid.tolist())
    times = grid
    times = times.view(-1, *([1] * z.ndim)).expand(-1, len(labels), -1, -1, -1)
    previous = previous_step = None
    for i in range(config.steps):
        t, next_t = times[i], times[i+1]
        if config.method == "heun" and i < config.steps - 1:
            z = model._heun_step(z, t, next_t, labels)
        elif config.method in {"heun", "euler"}:
            z = model._euler_step(z, t, next_t, labels)
        elif config.method == "ab2" or (config.method == "ab2h" and i > 0):
            step = next_t - t
            velocity = model._forward_sample(z, t, labels)
            z = ab2_update(z, velocity, previous, step, previous_step)
            previous, previous_step = velocity, step
        elif config.method == "ab2h":
            # Second-order start-up: one Heun step (same arithmetic as the
            # official _heun_step), keeping the velocity at t0 as AB2 history.
            step = next_t - t
            velocity = model._forward_sample(z, t, labels)
            predictor = z + step * velocity
            corrected = model._forward_sample(predictor, next_t, labels)
            z = z + step * (0.5 * (velocity + corrected))
            previous, previous_step = velocity, step
        elif config.method == "dpmpp2m":
            a, b, c0, c1 = coefficients[i]
            x_hat = predicted_image(model, z, t, labels)
            data = x_hat if c1 == 0.0 else c0 * x_hat + c1 * previous
            z = a * z + b * data
            previous = x_hat
        else:
            raise ValueError(config.method)
    return z
