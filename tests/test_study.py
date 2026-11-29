"""CPU controller failures must preserve existing study records before CUDA."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from jit_pilot.provenance import ROOT


class StudyControllerTests(unittest.TestCase):
    def rejected_resume(self,overlap=False):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);out=root/'study';out.mkdir();checkpoint=root/'checkpoint';checkpoint.write_text('unit-fixture')
            original=json.dumps({'identity':{'different':True},'selection_source':None})
            (out/'study.json').write_text(original);(out/'noise-seed-ranges.json').write_text('preserve this existing record')
            plan=json.loads((ROOT/'configs/study.json').read_text())
            if overlap:plan['final_seeds']=[plan['final_seeds'][0]]*2
            path=root/'plan.json';path.write_text(json.dumps(plan))
            result=subprocess.run([sys.executable,str(ROOT/'scripts/run_study.py'),'--checkpoint',str(checkpoint),
                '--output',str(out),'--plan',str(path),'--resume'],capture_output=True,text=True,timeout=30)
            self.assertNotEqual(result.returncode,0)
            self.assertIn('ranges overlap' if overlap else 'identity changed',result.stderr)
            self.assertEqual((out/'study.json').read_text(),original)
            self.assertEqual((out/'noise-seed-ranges.json').read_text(),'preserve this existing record')
            self.assertFalse((out/'qualification').exists())
    def test_identity_mismatch_preserves_existing_records(self):self.rejected_resume()
    def test_overlap_is_rejected_before_mutation_or_cuda(self):self.rejected_resume(True)
