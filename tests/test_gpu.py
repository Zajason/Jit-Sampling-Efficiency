"""Explicitly enabled real pretrained GPU qualification; no timing/FID claims."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from jit_pilot.lifecycle import execute_worker
from jit_pilot.provenance import ROOT

@unittest.skipUnless(os.environ.get('JIT_RUN_GPU_TESTS')=='1','GPU tests require explicit opt-in and official checkpoint')
class PretrainedGpuTests(unittest.TestCase):
    def test_official_parity_generation_and_clean_exit(self):
        checkpoint=Path(os.environ.get('JIT_CHECKPOINT',ROOT/'checkpoints/jit-b-16.pth'))
        self.assertTrue(checkpoint.is_file())
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            for mode in ['model','metric','health']:
                result=execute_worker([sys.executable,'-m','jit_pilot.preflight','--mode',mode,'--checkpoint',str(checkpoint),'--output',str(out/f'{mode}.json')],
                    out/f'{mode}.log',out/f'{mode}-worker.json',out/f'{mode}.json',timeout=300,exit_grace=30,cwd=ROOT)
                self.assertEqual(result['worker_exit'],'clean')
