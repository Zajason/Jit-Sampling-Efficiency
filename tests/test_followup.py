"""Numerical tests for the follow-up additions: DPM-Solver++(2M), AB2 with a
Heun start-up step (ab2h) and grids anchored at the guidance boundary.

These use analytic stand-in networks only. They make no claim about
pretrained-image quality."""
import math
import unittest
import torch
from jit_pilot.accounting import expected_network_passes, steps_for_budget
from jit_pilot.config import load_settings
from jit_pilot.samplers import Configuration, sample, dpmpp2m_coefficients, predicted_image
from jit_pilot.schedules import time_grid
from jit_pilot.upstream import ROOT, denoiser_class, verify_source


def official_model():
    path = ROOT / 'vendor/official-jit'
    verify_source(path)
    Denoiser = denoiser_class(path)

    class Network(torch.nn.Module):
        def forward(self, z, t, labels):
            return .2 * z + .1 * t.view(-1, 1, 1, 1) + .0001 * labels.view(-1, 1, 1, 1)
    model = Denoiser.__new__(Denoiser)
    torch.nn.Module.__init__(model)
    model.net = Network(); model.img_size = 4; model.noise_scale = 1.; model.num_classes = 1000
    model.cfg_scale = 3.; model.cfg_interval = (.1, 1.); model.t_eps = .05
    return model


class AnalyticVelocity:
    """Stand-in with a smooth velocity field dz/dt = cos(t) * z (no clamp).
    The Euler and Heun steps repeat the official arithmetic."""
    t_eps = .05

    def _forward_sample(self, z, t, labels):
        return torch.cos(t) * z

    def _euler_step(self, z, t, t_next, labels):
        return z + (t_next - t) * self._forward_sample(z, t, labels)

    def _heun_step(self, z, t, t_next, labels):
        v = self._forward_sample(z, t, labels)
        return z + (t_next - t) * .5 * (v + self._forward_sample(z + (t_next - t) * v, t_next, labels))


def run_dpmpp(x_hat, grid, z0):
    """DPM-Solver++(2M) on a scalar problem with a given data prediction."""
    z, previous = z0, None
    for (a, b, c0, c1), t in zip(dpmpp2m_coefficients(grid), grid):
        x = x_hat(z, t)
        z = a * z + b * (x if c1 == 0.0 else c0 * x + c1 * previous)
        previous = x
    return z


def rk4(f, t0, t1, z0, n=20000):
    h = (t1 - t0) / n; z = z0; t = t0
    for _ in range(n):
        k1 = f(t, z); k2 = f(t + h / 2, z + h / 2 * k1); k3 = f(t + h / 2, z + h / 2 * k2); k4 = f(t + h, z + h * k3)
        z += h / 6 * (k1 + 2 * k2 + 2 * k3 + k4); t += h
    return z


class AccountingTests(unittest.TestCase):
    def test_budgets(self):
        self.assertEqual(expected_network_passes('dpmpp2m', 25), 50)
        self.assertEqual(expected_network_passes('ab2h', 24), 50)
        self.assertEqual(steps_for_budget('ab2h', 50), 24)
        self.assertEqual(steps_for_budget('dpmpp2m', 50), 25)

    def test_heun_startup_rejects_insufficient_budget(self):
        for budget in (2, 3):
            with self.assertRaises(ValueError):
                steps_for_budget('ab2h', budget)
        self.assertEqual(steps_for_budget('ab2h', 4), 1)

    def test_instrumented_call_counts(self):
        model = official_model(); labels = torch.tensor([3, 93]); z = torch.randn(2, 3, 4, 4)
        for config in [Configuration('a', 'dpmpp2m', 25), Configuration('b', 'ab2h', 24),
                       Configuration('c', 'ab2h', 1), Configuration('d', 'dpmpp2m', 1),
                       Configuration('e', 'ab2h', 24, 2.0, 0.1), Configuration('f', 'ab2', 25, 0.5, 0.1)]:
            calls = []
            handle = model.net.register_forward_pre_hook(lambda *args: calls.append(1))
            try: result = sample(model, z, labels, config)
            finally: handle.remove()
            self.assertEqual(len(calls), expected_network_passes(config.method, config.steps), config.name)
            self.assertTrue(torch.isfinite(result).all())


class GridTests(unittest.TestCase):
    def test_unanchored_grid_is_unchanged(self):
        for power in [.5, 1., 2.]:
            torch.testing.assert_close(time_grid(25, power), torch.linspace(0., 1., 26).pow(power), rtol=0, atol=0)

    def test_anchor_places_a_node_at_the_guidance_boundary(self):
        for power in [.5, .75, 1., 1.5, 2.]:
            grid = time_grid(25, power, anchor=.1)
            self.assertEqual(float(grid[0]), 0.); self.assertEqual(float(grid[-1]), 1.)
            self.assertIn(.1, [round(float(t), 7) for t in grid])
            self.assertTrue(torch.all(grid[1:] > grid[:-1]))

    def test_invalid_anchors_are_rejected(self):
        for anchor in [-.1, 1., float('nan'), True]:
            with self.assertRaises(ValueError): Configuration('bad', 'ab2', 25, 1., anchor)


class DpmSolverTests(unittest.TestCase):
    def test_coefficients_reduce_to_first_order_where_lambda_is_infinite(self):
        grid = torch.linspace(0., 1., 6).tolist()
        coefficients = dpmpp2m_coefficients(grid)
        self.assertEqual(coefficients[0][2:], (1.0, 0.0))   # from t = 0
        self.assertEqual(coefficients[1][2:], (1.0, 0.0))   # previous lambda step infinite
        self.assertEqual(coefficients[-1][:2], (0.0, 1.0))  # last step returns D
        self.assertEqual(coefficients[-1][2:], (1.0, 0.0))
        self.assertNotEqual(coefficients[2][3], 0.0)

    def test_exact_for_constant_prediction(self):
        # x_hat = X gives z(1) = X exactly for any grid.
        for grid in [torch.linspace(0., 1., 8).tolist(), torch.linspace(0., 1., 8).pow(2).tolist()]:
            self.assertAlmostEqual(run_dpmpp(lambda z, t: 0.7, grid, 1.3), 0.7, places=12)

    def test_second_order_convergence(self):
        # dz/dt = (x_hat - z)/(1 - t) with x_hat = sin(3t) + 0.5 z on [0.1, 0.9].
        x_hat = lambda z, t: math.sin(3 * t) + .5 * z
        exact = rk4(lambda t, z: (x_hat(z, t) - z) / (1 - t), .1, .9, 1.)
        error = lambda n: abs(run_dpmpp(x_hat, torch.linspace(.1, .9, n + 1, dtype=torch.float64).tolist(), 1.) - exact)
        ratio = error(40) / error(80)
        self.assertGreater(ratio, 3.5); self.assertLess(ratio, 5.0)

    def test_predicted_image_matches_guided_x_prediction(self):
        model = official_model(); labels = torch.tensor([3, 93]); z = torch.randn(2, 3, 4, 4)
        for value in [.05, .5, .97]:
            t = torch.full((2, 1, 1, 1), value)
            x_c = model.net(z, t.flatten(), labels)
            x_u = model.net(z, t.flatten(), torch.full_like(labels, 1000))
            w = 3. if .1 < value < 1 else 1.
            torch.testing.assert_close(predicted_image(model, z, t, labels), x_u + w * (x_c - x_u), rtol=1e-5, atol=1e-5)


class StartupTests(unittest.TestCase):
    def error(self, method, steps, power):
        z0 = torch.ones(1, 1, 1, 1, dtype=torch.float64)
        z = sample(AnalyticVelocity(), z0, torch.tensor([0]), Configuration('x', method, steps, power))
        return abs(float(z) - math.exp(math.sin(1.)))

    def test_heun_startup_matches_heun_on_sqrt_grid(self):
        # t = u**0.5 has steps of size O(N**-0.5) near t = 0, which limits any
        # second-order method to about order 1.5 there (ratio near 2.8, not 4).
        # The Euler start-up makes AB2 first order (ratio near 2); a Heun
        # start-up brings it to Heun's own rate on this grid.
        ratio = lambda m: self.error(m, 40, .5) / self.error(m, 80, .5)
        self.assertLess(ratio('ab2'), 2.1)
        self.assertGreater(ratio('ab2h'), 2.3)
        self.assertLess(abs(ratio('ab2h') - ratio('heun')), .4)
        self.assertLess(self.error('ab2h', 80, .5), self.error('ab2', 80, .5) / 10)

    def test_ab2h_second_order_on_uniform_grid(self):
        ratio = self.error('ab2h', 40, 1.) / self.error('ab2h', 80, 1.)
        self.assertGreater(ratio, 3.5); self.assertLess(ratio, 4.5)


class FollowupConfigTests(unittest.TestCase):
    def test_followup_configs_resolve_with_exact_budgets(self):
        for name in ['followup-dpmpp.json', 'followup-dpmpp-budgets.json', 'followup-schedule.json']:
            settings, configs = load_settings(ROOT / 'configs' / name)
            self.assertEqual(configs[0].name, 'heun_50')
            if name != 'followup-dpmpp-budgets.json':
                for config in configs[1:]:
                    self.assertEqual(expected_network_passes(config.method, config.steps), 50, config.name)


if __name__ == '__main__': unittest.main()
