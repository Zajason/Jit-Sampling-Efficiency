"""Synthetic metadata checks for preserving complete generation after a controller stop."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from jit_pilot.provenance import source_identity, digest, sha256, write_json
from jit_pilot.recovery import generation_fingerprint, validate_import_metadata, verify_stage_identity


class GenerationRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.original = source_identity()
        self.current = copy.deepcopy(self.original)
        self.current['files']['scripts/run_extension.py'] = 'changed-controller-fixture'
        self.current['sha256'] = digest(self.current['files'])
        self.current['git_revision'] = 'new-controller-fixture'
        self.environment = dict(installed_packages=[
            'numpy==2.5.4', '-e git+https://github.com/Zajason/Jit-Sampling-Efficiency@'+'a'*40+'#egg=jit_sampling_efficiency'],
            gpu='synthetic-fixture', cuda='fixture', platform='fixture', torch_num_threads=8)
        self.settings = {'samples':4}
        self.identity = dict(plan={'fixture':True}, source=self.current, checkpoint_sha256='fixture', upstream={'fixture':True})
        self.manifest = dict(status='complete', settings=self.settings, checkpoint_sha256='fixture',
            upstream=self.identity['upstream'], identity={'source':self.original},
            packages=self.environment['installed_packages'], gpu='synthetic-fixture', cuda='fixture', platform='fixture')
        self.parent = dict(identity=dict(plan=self.identity['plan'], source=self.original))
        self.worker = dict(artifacts_complete=True, worker_exit='clean', returncode=0,
                           gpu_health_after_stage='healthy', environment_match=False)
        self.before = dict(status='healthy', environment=self.environment,
                           probes=[dict(status='complete', source=self.original)])
        self.after = copy.deepcopy(self.before)
        self.after['environment']['installed_packages'][1] = self.after['environment']['installed_packages'][1].replace('a'*40,'b'*40)
        self.health_worker = dict(artifacts_complete=True, worker_exit='clean', returncode=0)

    def validate(self):
        return validate_import_metadata(self.manifest, self.parent, self.worker, self.before,
            self.after, self.health_worker, self.settings, self.identity, self.environment)

    def test_controller_only_change_with_original_clean_exit_can_be_imported(self):
        self.assertEqual(self.validate(), self.original)
        self.assertFalse(self.worker['environment_match'])  # Original raw record is untouched.

    def test_changed_generation_code_is_rejected(self):
        self.current['files']['src/jit_pilot/samplers.py'] = 'changed-sampler'
        self.current['sha256'] = digest(self.current['files'])
        with self.assertRaisesRegex(ValueError, 'Generation implementation changed'): self.validate()

    def test_partial_generation_or_unclean_workers_are_rejected(self):
        for key, value in [('artifacts_complete',False), ('worker_exit','error'), ('returncode',1), ('gpu_health_after_stage','unchecked')]:
            original = self.worker[key]; self.worker[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError): self.validate()
            self.worker[key] = original
        self.manifest['status'] = 'running'
        with self.assertRaises(ValueError): self.validate()

    def test_real_environment_drift_or_wrong_health_source_is_rejected(self):
        self.after['environment']['torch_num_threads'] = 4
        with self.assertRaises(ValueError): self.validate()
        self.after['environment']['torch_num_threads'] = 8
        self.after['probes'][0]['source'] = self.current
        with self.assertRaises(ValueError): self.validate()

    def test_current_dependency_drift_is_rejected(self):
        current = copy.deepcopy(self.environment); current['installed_packages'][0] = 'numpy==different'
        with self.assertRaises(ValueError):
            validate_import_metadata(self.manifest, self.parent, self.worker, self.before, self.after,
                self.health_worker, self.settings, self.identity, current)

    def test_corrupt_source_digest_is_rejected(self):
        self.original['sha256'] = 'wrong'
        with self.assertRaises(ValueError): generation_fingerprint(self.original)

    def test_import_identity_detects_changed_manifest_and_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); run = root/'replication-1'; run.mkdir()
            write_json(run/'manifest.json', self.manifest); write_json(run/'artifacts.json', {'fixture':True})
            evidence = root/'replication-1-import-evidence'; evidence.mkdir()
            write_json(evidence/'worker.json', self.worker)
            request = {'source':'synthetic-fixture'}
            self.identity['imports'] = {'replication-1':request}
            record = dict(status='verified-complete-generation-import', controller_source=self.current,
                original_source=self.original, request=request, manifest_sha256=sha256(run/'manifest.json'),
                artifacts_sha256=sha256(run/'artifacts.json'), generation_files=generation_fingerprint(self.original),
                evidence_files={'worker.json':sha256(evidence/'worker.json')})
            write_json(root/'replication-1-generation-import.json', record)
            verify_stage_identity(run, self.settings, self.identity)
            write_json(evidence/'worker.json', {'changed':True})
            with self.assertRaises(ValueError): verify_stage_identity(run, self.settings, self.identity)
            write_json(evidence/'worker.json', self.worker)
            write_json(run/'manifest.json', dict(self.manifest, status='running'))
            with self.assertRaises(ValueError): verify_stage_identity(run, self.settings, self.identity)
