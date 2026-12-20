"""Shared solver budgets; a pass is a sample-equivalent transformer evaluation."""
def positive_integer(value, name):
    if type(value) is not int or value < 1:
        raise ValueError(f'{name} must be a positive integer')
    return value


METHODS = ('euler', 'heun', 'ab2', 'ab2h', 'dpmpp2m')


def guided_evaluations(method, steps):
    positive_integer(steps, 'steps')
    if method not in METHODS:
        raise ValueError(f'Unknown method: {method}')
    if method == 'heun':
        return 2 * steps - 1  # official: last step is Euler
    if method == 'ab2h':
        return steps + 1  # Heun start-up step, then one velocity per AB2 step
    return steps


def expected_network_passes(method, steps):
    return 2 * guided_evaluations(method, steps)


def steps_for_budget(method, budget):
    positive_integer(budget, 'budget')
    if method not in METHODS or budget < 2:
        raise ValueError('Unknown method or insufficient budget')
    if method == 'heun':
        return (budget + 2) // 4
    if method == 'ab2h':
        if budget < 4:
            raise ValueError('Heun-start AB2 requires at least four passes')
        return budget // 2 - 1
    return budget // 2


def accounting(method, steps, batch_size, samples):
    positive_integer(batch_size, 'batch_size'); positive_integer(samples, 'samples')
    passes = expected_network_passes(method, steps)
    return dict(solver_steps=steps, guided_velocity_evaluations=guided_evaluations(method, steps),
                actual_forward_calls_per_batch=passes, sample_equivalent_passes_per_image=passes,
                sample_equivalent_passes_per_full_batch=passes * batch_size,
                generation_sample_equivalent_passes=passes * samples)
