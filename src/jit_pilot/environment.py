"""Compare dependencies without confusing editable metadata with imported code."""
from copy import deepcopy
import re

_PROJECT_EDITABLE = re.compile(
    r'^(-e git\+https://github\.com/Zajason/Jit-Sampling-Efficiency@)'
    r'[0-9a-f]{40}(#egg=jit_sampling_efficiency)$')


def dependency_environment(environment):
    """Preserve every field except this project's live editable-checkout HEAD.

    Raw pip freeze remains in every report. Actual execution code must be
    checked independently through its immutable source identity or the complete
    generation-code fingerprint when importing an already finished dataset.
    """
    result = deepcopy(environment)
    result['installed_packages'] = [
        _PROJECT_EDITABLE.sub(r'\1<execution-source-recorded-separately>\2', line)
        for line in result['installed_packages']]
    return result


def environments_match(before, after, source_before, source_after):
    return (source_before == source_after
            and dependency_environment(before) == dependency_environment(after))
