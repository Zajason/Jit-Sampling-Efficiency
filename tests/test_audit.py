"""Synthetic artifact fixtures only; these are not pretrained generation results."""
import csv
import json
from pathlib import Path
import tempfile
import unittest
from PIL import Image
from jit_pilot.audit import audit_run
from jit_pilot.run import labels_for
from jit_pilot.provenance import ROOT,write_json,make_receipt

class AuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        s=json.loads((ROOT/'configs/pilot.json').read_text());s.update(samples=4,batch_size=4,repeats=3,configurations=['heun_50'])
        write_json(self.root/'manifest.json',dict(status='complete',settings=s,checkpoint_sha256='synthetic-unit-fixture'))
        write_json(self.root/'pairs.json',[dict(id=i,label=y,noise_seed=s['seed']+i) for i,y in enumerate(labels_for(4,s['seed']))])
        write_json(self.root/'timings.json',dict(batch_ms={'heun_50':[4.,4.,4.]},peak_allocated_bytes={'heun_50':[100,100,100]},orders=[['heun_50']]*3))
        self.row=dict(configuration='heun_50',steps=50,schedule_power=1.,batch_size=4,network_passes_per_image=198,actual_forward_calls_per_batch=198,guided_velocity_evaluations=99,median_batch_ms=4.,batch_ms_p25=4.,batch_ms_p75=4.,amortized_ms_per_image=1.,speedup_vs_heun_50=1.,peak_allocated_gib=100/1024**3)
        self.summary()
        folder=self.root/'samples/heun_50';folder.mkdir(parents=True)
        for i in range(4):Image.new('RGB',(256,256)).save(folder/f'{i:06d}.png')
    def summary(self):
        with (self.root/'summary.csv').open('w',newline='') as stream:
            w=csv.DictWriter(stream,fieldnames=self.row);w.writeheader();w.writerow(self.row)
    def test_fixture_is_audited(self):
        make_receipt(self.root);self.assertEqual(audit_run(self.root,require_receipt=True)['images'],4)
    def test_new_metric_audit_requires_its_receipt(self):
        # Reuse report structure solely as a synthetic unit fixture, not a FID run.
        report=json.loads((ROOT/'docs/experiment-artifacts/2026-11-05/uniform-screen/fid_screen.json').read_text())
        report['sample_count_per_configuration']=4;report['metrics']={'heun_50':report['metrics']['heun_50']}
        write_json(self.root/'fid_screen.json',report);make_receipt(self.root)
        with self.assertRaises(FileNotFoundError):audit_run(self.root,True,require_receipt=True)
    def test_wrong_image_shape(self):
        Image.new('RGB',(32,32)).save(self.root/'samples/heun_50/000000.png')
        with self.assertRaises(ValueError):audit_run(self.root)
    def test_missing_or_corrupt_image(self):
        p=self.root/'samples/heun_50/000000.png';p.unlink()
        with self.assertRaises(ValueError):audit_run(self.root)
        p.write_text('corrupt')
        with self.assertRaises(OSError):audit_run(self.root)
    def test_wrong_pair_assignment(self):
        pairs=json.loads((self.root/'pairs.json').read_text());pairs[0]['label']=(pairs[0]['label']+1)%1000;write_json(self.root/'pairs.json',pairs)
        with self.assertRaises(ValueError):audit_run(self.root)
    def test_incorrect_summary(self):
        for field,value in [('actual_forward_calls_per_batch',1),('amortized_ms_per_image',100),('speedup_vs_heun_50',2),('batch_ms_p25',3),('batch_ms_p75',5),('peak_allocated_gib',1)]:
            original=self.row[field];self.row[field]=value;self.summary()
            with self.assertRaises(ValueError):audit_run(self.root)
            self.row[field]=original
    def test_incomplete_and_tampered_artifacts(self):
        make_receipt(self.root);m=json.loads((self.root/'manifest.json').read_text());m['checkpoint_sha256']='changed';write_json(self.root/'manifest.json',m)
        with self.assertRaises(ValueError):audit_run(self.root,require_receipt=True)
        m['status']='running';write_json(self.root/'manifest.json',m)
        with self.assertRaises(ValueError):audit_run(self.root)
