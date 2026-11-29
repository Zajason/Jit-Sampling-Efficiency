import copy
import json
from pathlib import Path
import tempfile
import unittest
from jit_pilot.analysis import load_results,final_summary,pareto
from jit_pilot.provenance import ROOT

class AnalysisTests(unittest.TestCase):
    def setUp(self):
        self.rows=load_results(ROOT/'docs/experiment-artifacts/2026-11-05/uniform-screen')
    def test_missing_final_fid_yields_no_conclusion(self):
        rows=[dict(r,fid=None) for r in self.rows]
        self.assertEqual(final_summary(rows),[])
    def test_one_repeat_has_no_sd(self):
        summary=final_summary(self.rows)
        self.assertTrue(all(r['repeats']==1 and r['fid_sd'] is None for r in summary))
    def test_two_repeats_and_target_calculation(self):
        rows=self.rows+[dict(r,run='repeat2',seed=r['seed']+10000) for r in self.rows]
        summary=final_summary(rows)
        reference=next(r for r in summary if r['configuration']=='heun_50')
        self.assertEqual(reference['fid_ratio_per_repeat'],[1.,1.]);self.assertEqual(reference['fid_sd'],0.)
    def test_duplicate_seeds_and_unequal_counts_rejected(self):
        with self.assertRaises(ValueError):final_summary(self.rows+[dict(r,run='repeat2') for r in self.rows])
        changed=copy.deepcopy(self.rows);changed[1]['samples']=3000
        with self.assertRaises(ValueError):final_summary(changed)
    def test_pareto_excludes_dominated_points(self):
        frontier=pareto(self.rows)
        self.assertIn('heun_50',{r['configuration'] for r in frontier})
        self.assertNotIn('euler_5',{r['configuration'] for r in frontier})
    def test_incomplete_generation_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp)/'manifest.json').write_text(json.dumps({'status':'running'}))
            with self.assertRaises(ValueError):load_results(tmp)
