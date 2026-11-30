"""Changing publication metadata must not hide actual source/dependency drift."""
import copy
import unittest
from jit_pilot.environment import dependency_environment, environments_match


class EnvironmentTests(unittest.TestCase):
    def setUp(self):
        self.source = dict(git_revision='frozen-worktree', files={'run.py':'same'}, sha256='same')
        self.before = dict(installed_packages=[
            'numpy==2.5.4',
            '-e git+https://github.com/Zajason/Jit-Sampling-Efficiency@'+'a'*40+'#egg=jit_sampling_efficiency',
            'torch_fidelity @ git+https://github.com/LTH14/torch-fidelity.git@'+'b'*40],
            driver='580', torch_num_threads=8, runtime_controls={'OMP_NUM_THREADS':'8'})

    def test_only_editable_checkout_revision_can_change_with_fixed_execution(self):
        after = copy.deepcopy(self.before)
        after['installed_packages'][1] = after['installed_packages'][1].replace('a'*40, 'c'*40)
        self.assertTrue(environments_match(self.before, after, self.source, self.source))
        self.assertIn('a'*40, self.before['installed_packages'][1])
        self.assertIn('c'*40, after['installed_packages'][1])

    def test_execution_source_changes_always_block(self):
        for key, value in [('git_revision','changed'), ('files',{'run.py':'changed'}), ('sha256','changed')]:
            source = dict(self.source, **{key:value})
            with self.subTest(key=key):
                self.assertFalse(environments_match(self.before, self.before, self.source, source))

    def test_real_dependency_driver_and_thread_changes_block(self):
        for field, value in [('driver','581'), ('torch_num_threads',4), ('runtime_controls',{'OMP_NUM_THREADS':'4'})]:
            after = dict(self.before, **{field:value})
            with self.subTest(field=field):
                self.assertFalse(environments_match(self.before, after, self.source, self.source))
        for index in [0,2]:
            after = copy.deepcopy(self.before); after['installed_packages'][index] += '-changed'
            self.assertFalse(environments_match(self.before, after, self.source, self.source))

    def test_other_repository_or_package_is_never_normalized(self):
        for part, replacement in [('Zajason','someone-else'), ('jit_sampling_efficiency','another_package')]:
            after = copy.deepcopy(self.before)
            after['installed_packages'][1] = after['installed_packages'][1].replace(part, replacement)
            self.assertFalse(environments_match(self.before, after, self.source, self.source))
