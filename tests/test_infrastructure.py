import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from jit_pilot.accounting import steps_for_budget,expected_network_passes,accounting
from jit_pilot.config import resolve_settings,validate_noise_ranges
from jit_pilot.provenance import ROOT,write_json,make_receipt,verify_receipt,make_identity,verify_identity
from jit_pilot.lifecycle import execute_worker,WorkerFailure,verify_stage_worker
from jit_pilot.audit import verify_stats,verify_fid_report

BASE=json.loads((ROOT/'configs/pilot.json').read_text())

class ConfigTests(unittest.TestCase):
    def test_invalid_settings(self):
        for key,value in [('samples',True),('samples',0),('batch_size',1.5),('repeats',2),('seed',-1),('cfg',float('nan')),('cfg',float('inf')),('precision','fp16'),('configurations',['missing']),('configurations',['heun_50','heun_50']),('t_eps',.1)]:
            with self.subTest(key=key,value=value),self.assertRaises(ValueError):resolve_settings(dict(BASE,**{key:value}))
    def test_seed_ranges_include_all_image_ids(self):
        validate_noise_ranges([BASE,dict(BASE,seed=BASE['seed']+BASE['samples'])])
        with self.assertRaises(ValueError):validate_noise_ranges([BASE,dict(BASE,seed=BASE['seed']+BASE['samples']-1)])
    def test_study_budgets_and_counts(self):
        for method in ['euler','heun','ab2']:
            for budget in [10,20,30,50,100]:
                steps=steps_for_budget(method,budget)
                self.assertLessEqual(expected_network_passes(method,steps),budget)
                self.assertGreater(expected_network_passes(method,steps+1),budget)
        self.assertEqual(accounting('heun',50,4,64)['generation_sample_equivalent_passes'],198*64)
    def test_all_committed_configs(self):
        for name in ['pilot.json','quality-screen.json','solver-budgets.json']:
            resolve_settings(json.loads((ROOT/'configs'/name).read_text()))

class ProvenanceTests(unittest.TestCase):
    def test_receipt_cannot_omit_an_existing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);write_json(root/'a.json',{});write_json(root/'b.json',{})
            receipt=make_receipt(root);del receipt['files']['b.json'];write_json(root/'artifacts.json',receipt)
            with self.assertRaises(ValueError):verify_receipt(root)
    def test_atomic_write_and_corruption_detection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);write_json(root/'data.json',{'a':1});make_receipt(root);verify_receipt(root)
            (root/'data.json').write_text('{}')
            with self.assertRaises(ValueError):verify_receipt(root)
            with self.assertRaises(ValueError):write_json(root/'bad.json',{'bad':float('nan')})
            self.assertFalse((root/'bad.json').exists())
    def test_receipt_rejects_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);write_json(root/'artifacts.json',{'files':{'../escape':'x'}})
            with self.assertRaises(ValueError):verify_receipt(root)
    def test_identity_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            cp=Path(tmp)/'checkpoint';cp.write_text('a')
            identity=make_identity(BASE,cp,{},{});verify_identity({'identity':identity},identity)
            for settings,environment in [(dict(BASE,cfg=2.),{}),(BASE,{'torch':'other'})]:
                with self.assertRaises(ValueError):verify_identity({'identity':identity},make_identity(settings,cp,{},environment))
            cp.write_text('b')
            with self.assertRaises(ValueError):verify_identity({'identity':identity},make_identity(BASE,cp,{},{}))
    def test_stats_rejects_unpinned_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'stats.npz';p.write_text('wrong')
            with self.assertRaises(ValueError):verify_stats(p)
    def test_fid_provenance_and_nonfinite(self):
        root=ROOT/'docs/experiment-artifacts/2026-11-05/uniform-screen'
        report=json.loads((root/'fid_screen.json').read_text());manifest=json.loads((root/'manifest.json').read_text())
        verify_fid_report(report,manifest)
        for field,value in [('stats_sha256','bad'),('sample_count_per_configuration',1000)]:
            with self.assertRaises(ValueError):verify_fid_report(dict(report,**{field:value}),manifest)
        for value in [float('nan'),-1.]:
            report['metrics']['heun_50']['frechet_inception_distance']=value
            with self.assertRaises(ValueError):verify_fid_report(report,manifest)

class LifecycleTests(unittest.TestCase):
    def test_stage_acceptance_requires_artifacts_exit_and_health(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'worker.json'
            valid=dict(artifacts_complete=True,worker_exit='clean',returncode=0,gpu_health_after_stage='healthy')
            write_json(p,valid);verify_stage_worker(p)
            for field,value in [('artifacts_complete',False),('worker_exit','timed_out'),('returncode',1),('gpu_health_after_stage','unchecked'),('environment_match',False)]:
                write_json(p,dict(valid,**{field:value}))
                with self.subTest(field=field),self.assertRaises(ValueError):verify_stage_worker(p)
    def test_controller_interrupt_stops_and_reaps_child(self):
        import os,time
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            # Interrupt the controller's sleep only; subprocess.wait must keep
            # its real clock so the termination/reaping path can execute.
            with patch('jit_pilot.lifecycle.time') as controller_clock:
                controller_clock.monotonic.side_effect=time.monotonic
                controller_clock.sleep.side_effect=KeyboardInterrupt
                with self.assertRaises(KeyboardInterrupt):
                    execute_worker([sys.executable,'-c','import time;time.sleep(10)'],root/'log',root/'worker.json',terminate_grace=.2)
            outcome=json.loads((root/'worker.json').read_text())
            self.assertEqual(outcome['worker_exit'],'interrupted');self.assertIsNotNone(outcome['returncode'])
            with self.assertRaises(ProcessLookupError):os.kill(outcome['pid'],0)
    def worker(self,code,sentinel=False,**kwargs):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);done=root/'done.json'
            try:
                result=execute_worker([sys.executable,'-c',code.replace('SENTINEL',repr(str(done)))],root/'log',root/'worker.json',done if sentinel else None,**kwargs)
            except WorkerFailure:
                self.last=json.loads((root/'worker.json').read_text());raise
            self.last=result;return result
    def test_clean_exit(self):self.assertEqual(self.worker('print("ok")')['worker_exit'],'clean')
    def test_crash(self):
        with self.assertRaises(WorkerFailure):self.worker('raise RuntimeError("test")')
        self.assertEqual(self.last['worker_exit'],'error')
    def test_success_exit_without_required_artifacts(self):
        with self.assertRaises(WorkerFailure):self.worker('pass',True)
    def test_hang_after_saved_artifact_is_failure(self):
        with self.assertRaises(WorkerFailure):
            self.worker('import json,time;open(SENTINEL,"w").write(json.dumps({"status":"complete"}));time.sleep(10)',True,exit_grace=.1,terminate_grace=.2)
        self.assertTrue(self.last['artifacts_complete']);self.assertEqual(self.last['worker_exit'],'timed_out')
    def test_hang_before_artifact(self):
        with self.assertRaises(WorkerFailure):self.worker('import time;time.sleep(10)',timeout=.2,terminate_grace=.2)
        self.assertFalse(self.last['artifacts_complete'])
