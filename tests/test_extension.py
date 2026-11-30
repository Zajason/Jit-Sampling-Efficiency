"""Synthetic design/controller tests, never pretrained experiment results."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from jit_pilot.extension import load_extension, build_stages, summarize_stages
from jit_pilot.provenance import ROOT, sha256


class ExtensionTests(unittest.TestCase):
    def setUp(self):
        self.plan, self.stages, self.ranges = load_extension(ROOT/'configs/extension.json')
        self.selection = json.loads((ROOT/self.plan['selection']).read_text())

    def test_counts_and_intentional_cross_guidance_pairing(self):
        self.assertEqual(sum(s['settings']['samples']*3 for s in self.stages), 102000)
        self.assertEqual(len(self.ranges), 4)
        first, second = self.stages[-2:]
        left, right = dict(first['settings']), dict(second['settings'])
        left.pop('cfg'); right.pop('cfg')
        self.assertEqual(left, right)

    def test_overlap_and_historical_seed_reuse_rejected(self):
        for seed in [self.plan['blocks'][0]['seed']+9999, 20281106]:
            plan = copy.deepcopy(self.plan); plan['blocks'][1]['seed'] = seed
            with self.assertRaises(ValueError): build_stages(plan, self.selection)

    def test_frozen_controls_cannot_silently_shrink_or_select(self):
        changes = [('samples', 5000), ('cfg_values', [5.0]), ('name', '../escape')]
        for key, value in changes:
            plan = copy.deepcopy(self.plan); plan['blocks'][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError): build_stages(plan, self.selection)
        selection = copy.deepcopy(self.selection); selection['finalists'][2]['steps'] = 50
        with self.assertRaises(ValueError): build_stages(self.plan, selection)

    def test_duplicate_conditions_and_stage_names_rejected(self):
        plan = copy.deepcopy(self.plan); plan['blocks'][-1]['cfg_values'] = [1., 1.]
        with self.assertRaises(ValueError): build_stages(plan, self.selection)
        plan = copy.deepcopy(self.plan); plan['blocks'][1]['name'] = plan['blocks'][0]['name']
        with self.assertRaises(ValueError): build_stages(plan, self.selection)

    def rows(self, stage):
        return [dict(configuration=name, run=stage['name'], seed=stage['settings']['seed'],
                     samples=stage['settings']['samples'], fid=fid, amortized_ms_per_image=latency)
                for name, fid, latency in [('heun_50', 10., 200.), ('euler_25', 12., 50.), ('ab2_25', 10.5, 50.)]]

    def test_zero_and_one_repeat_never_fabricate_variation(self):
        empty = summarize_stages({}, self.stages)
        self.assertEqual(empty['primary'], []); self.assertEqual(len(empty['pending']), 5)
        stage = self.stages[0]
        result = summarize_stages({stage['name']: self.rows(stage)}, self.stages)
        self.assertTrue(all(r['fid_sd'] is None for r in result['primary']))
        ab2 = next(r for r in result['measurements'] if r['configuration'] == 'ab2_25')
        self.assertTrue(ab2['observed_target_met'])

    def test_exploratory_checks_are_not_counted_as_primary_repeats(self):
        result = summarize_stages({s['name']:self.rows(s) for s in self.stages}, self.stages)
        self.assertEqual(result['pending'], [])
        self.assertTrue(all(r['repeats'] == 3 and r['fid_sd'] == 0 for r in result['primary']))
        self.assertEqual(sum(r['kind'] == 'exploratory' for r in result['measurements']), 6)

    def test_missing_fid_and_changed_count_are_rejected(self):
        stage = self.stages[0]
        for key, value in [('fid', None), ('samples', 2000), ('seed', 0)]:
            rows = self.rows(stage); rows[1][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                summarize_stages({stage['name']:rows}, self.stages)

    def test_dry_run_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'not-created'
            result = subprocess.run([sys.executable, str(ROOT/'scripts/run_extension.py'), '--dry-run', '--output', str(out)],
                                    capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)['generated_images'], 102000)
            self.assertFalse(out.exists())

    def test_identity_mismatch_preserves_records_before_cuda(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); out = root/'study'; out.mkdir()
            checkpoint = root/'checkpoint'; checkpoint.write_text('synthetic-unit-fixture')
            plan = copy.deepcopy(self.plan); plan['checkpoint_sha256'] = sha256(checkpoint)
            path = root/'plan.json'; path.write_text(json.dumps(plan))
            original = json.dumps({'identity':{'changed':True}})
            (out/'study.json').write_text(original)
            (out/'status.json').write_text('preserve original status')
            result = subprocess.run([sys.executable, str(ROOT/'scripts/run_extension.py'), '--resume', '--plan', str(path),
                                     '--checkpoint', str(checkpoint), '--output', str(out)], capture_output=True, text=True, timeout=30)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('identity changed', result.stderr)
            self.assertEqual((out/'study.json').read_text(), original)
            self.assertEqual((out/'status.json').read_text(), 'preserve original status')
            self.assertFalse((out/'qualification').exists())

    def test_exporter_rejects_pending_study_without_creating_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); study = root/'study'; study.mkdir()
            identity = dict(plan=self.plan, checkpoint_sha256=self.plan['checkpoint_sha256'])
            (study/'study.json').write_text(json.dumps(dict(identity=identity, stages=self.stages)))
            (study/'status.json').write_text(json.dumps(dict(status='running', completed=[])))
            for extra, message in [([], 'Extension is incomplete'), (['--allow-partial'], 'No completed audited stage')]:
                out = root/'archive'
                result = subprocess.run([sys.executable, str(ROOT/'scripts/export_extension.py'), '--study', str(study),
                                         '--output', str(out), *extra], capture_output=True, text=True, timeout=30)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)
                self.assertFalse(out.exists())
