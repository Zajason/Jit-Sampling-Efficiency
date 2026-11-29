"""Shared solver budgets; a pass is a sample-equivalent transformer evaluation."""
def positive_integer(value, name):
    if type(value) is not int or value < 1:
        raise ValueError(f'{name} must be a positive integer')
    return value


def guided_evaluations(method, steps):
    positive_integer(steps, 'steps')
    if method not in {'euler', 'heun', 'ab2'}:
        raise ValueError(f'Unknown method: {method}')
    return 2 * steps - 1 if method == 'heun' else steps


def expected_network_passes(method, steps):
    return 2 * guided_evaluations(method, steps)


def steps_for_budget(method, budget):
    positive_integer(budget, 'budget')
    if method not in {'euler', 'heun', 'ab2'} or budget < 2:
        raise ValueError('Unknown method or insufficient budget')
    return (budget + 2) // 4 if method == 'heun' else budget // 2


def accounting(method, steps, batch_size, samples):
    positive_integer(batch_size, 'batch_size'); positive_integer(samples, 'samples')
    passes = expected_network_passes(method, steps)
    return dict(solver_steps=steps, guided_velocity_evaluations=guided_evaluations(method, steps),
                actual_forward_calls_per_batch=passes, sample_equivalent_passes_per_image=passes,
                sample_equivalent_passes_per_full_batch=passes * batch_size,
                generation_sample_equivalent_passes=passes * samples)
