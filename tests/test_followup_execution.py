"""Synthetic protocol/analysis/controller checks, never pretrained results."""
import copy
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from jit_pilot.followup import DESIGN, load_followup, summarize_followup
from jit_pilot.provenance import ROOT
from jit_pilot.samplers import dpmpp2m_coefficients


def rows_for(stage):
    return [dict(configuration=c['name'], samples=stage['settings']['samples'],seed=stage['settings']['seed'],
        fid=10.,amortized_ms_per_image=40. if c['name']=='heun_50' else 10.) for c in stage['configurations']]


class FollowupExecutionTests(unittest.TestCase):
    def setUp(self):self.plan,self.ranges=load_followup();self.stages=self.plan['stages']

    def test_exact_frozen_counts_and_new_ranges(self):
        self.assertEqual(sum(s['settings']['samples']*len(s['configurations']) for s in self.stages),106000)
        self.assertEqual(self.ranges,[(20381106,20391105),(20401106,20403105),(20421106,20426105)])

    def test_config_or_protocol_edits_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'configs').mkdir();(root/'docs').mkdir()
            for name in ['docs/followup-protocol.md']+['configs/'+d[1] for d in DESIGN]:shutil.copy2(ROOT/name,root/name)
            load_followup(root)
            path=root/'configs/followup-dpmpp.json';path.write_text(path.read_text()+' ')
            with self.assertRaises(ValueError):load_followup(root)
            shutil.copy2(ROOT/'configs/followup-dpmpp.json',path)
            (root/'docs/followup-protocol.md').write_text('changed')
            with self.assertRaises(ValueError):load_followup(root)

    def test_missing_stages_stay_pending_without_decisions(self):
        result=summarize_followup({},self.stages)
        self.assertEqual(result['decisions'],{})
        self.assertEqual(len(result['pending']),3)

    def test_main_margin_is_one_sided_and_retains_adverse_direction(self):
        rows=rows_for(self.stages[0])
        next(r for r in rows if r['configuration']=='ab2_25')['fid']=6.
        for value,wins,adverse in [(5.8,True,False),(5.95,False,False),(6.3,False,True)]:
            next(r for r in rows if r['configuration']=='dpmpp2m_25')['fid']=value
            r=summarize_followup({'comparison':rows},self.stages)['decisions']['dpmpp_vs_ab2']
            self.assertEqual(r['dpmpp_beats_ab2'],wins);self.assertEqual(r['ab2_lower_by_more_than_margin'],adverse)
        self.assertEqual(len(summarize_followup({'comparison':rows},self.stages)['pending']),2)

    def test_schedule_margin_and_same_run_reference(self):
        rows=rows_for(self.stages[2])
        names=['ab2h_24_a0.1','ab2h_24_p0.5_a0.1','ab2h_24_p2_a0.1']
        for name,value in zip(names,[9.7,10.3,9.95]):next(r for r in rows if r['configuration']==name)['fid']=value
        result=summarize_followup({'schedule-validation':rows},self.stages)
        choices={r['configuration']:r['outcome'] for r in result['decisions']['schedules']}
        self.assertEqual([choices[n] for n in names],['helps','worse','tied-within-margin'])
        self.assertNotIn('dpmpp_vs_ab2',result['decisions'])
        self.assertNotIn('fid_sd',result)

    def test_invalid_fid_count_and_duplicate_results_rejected(self):
        rows=rows_for(self.stages[0])
        for mutate in [lambda r:r[0].update(fid=None),lambda r:r[0].update(fid=float('nan')),
                       lambda r:r[0].update(samples=2000),lambda r:r.append(r[0])]:
            bad=copy.deepcopy(rows);mutate(bad)
            with self.assertRaises((ValueError,TypeError)):summarize_followup({'comparison':bad},self.stages)

    def test_dry_run_does_not_create_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'new'
            result=subprocess.run([sys.executable,str(ROOT/'scripts/run_followup.py'),'--dry-run','--output',str(out)],capture_output=True,text=True,cwd=ROOT,check=True)
            self.assertEqual(json.loads(result.stdout)['generated_images'],106000);self.assertFalse(out.exists())

    def test_incomplete_export_rejected_before_destination_creation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);study=root/'study';study.mkdir();out=root/'archive'
            (study/'study.json').write_text(json.dumps(dict(identity=dict(plan=self.plan),stages=self.stages)))
            (study/'status.json').write_text(json.dumps(dict(status='running',completed=['comparison'])))
            result=subprocess.run([sys.executable,str(ROOT/'scripts/export_followup.py'),'--study',str(study),'--output',str(out)],capture_output=True,text=True,cwd=ROOT)
            self.assertNotEqual(result.returncode,0);self.assertIn('Follow-up incomplete',result.stderr);self.assertFalse(out.exists())

    def test_interior_dpm_update_matches_exponential_reference_form(self):
        grid=[.1,.19,.38,.62,.9]
        coefficients=dpmpp2m_coefficients(grid)
        for n in range(1,len(grid)-1):
            prev,t,next_t=grid[n-1:n+2]
            lam=lambda x:math.log(x/(1-x))
            h=lam(next_t)-lam(t);r=(lam(t)-lam(prev))/h
            z,x_old,x_now=.73,-.12,.56
            phi=math.expm1(-h)
            expected=(1-next_t)/(1-t)*z-next_t*phi*x_now-.5*next_t*phi*(x_now-x_old)/r
            a,b,c0,c1=coefficients[n]
            self.assertAlmostEqual(a*z+b*(c0*x_now+c1*x_old),expected,places=13)
