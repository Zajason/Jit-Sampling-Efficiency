"""Opt-in CUDA qualification, always outside sampler timing."""
import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import torch
from .provenance import ROOT,sha256,write_json,source_identity
from .upstream import verify_source,load_model


def environment():
    packages={name:importlib.metadata.version(name) for name in ['torch','torchvision','numpy','Pillow','einops','torch-fidelity']}
    return dict(python=sys.version,platform=platform.platform(),packages=packages,cuda=torch.version.cuda,
        installed_packages=subprocess.check_output([sys.executable,'-m','pip','freeze'],text=True).splitlines(),
        torch_num_threads=torch.get_num_threads(),torch_num_interop_threads=torch.get_num_interop_threads(),
        runtime_controls={k:os.environ.get(k) for k in ['OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','CUDA_VISIBLE_DEVICES','NVIDIA_TF32_OVERRIDE','CUBLAS_WORKSPACE_CONFIG']},
        gpu=torch.cuda.get_device_name(0),capability=list(torch.cuda.get_device_capability(0)),
        driver=subprocess.check_output(['nvidia-smi','--query-gpu=driver_version','--format=csv,noheader'],text=True).strip())


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=['tensor','model','metric','health'],required=True)
    p.add_argument('--checkpoint',type=Path);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():p.error('Qualification output must be new')
    if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported():p.error('CUDA bf16 required')
    upstream=verify_source(ROOT/'vendor/official-jit')
    torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False;torch.backends.cudnn.benchmark=False
    x=torch.ones((32,32),device='cuda');assert torch.isfinite(x@x).all();del x
    report=dict(status='complete',mode=a.mode,timed=False,environment=environment(),upstream=upstream,source=source_identity())
    if a.mode=='model':
        if not a.checkpoint or not a.checkpoint.is_file():p.error('Official checkpoint required')
        model=load_model(ROOT/'vendor/official-jit',a.checkpoint,torch.device('cuda'))
        from .samplers import Configuration,sample
        from .run import noise_for
        z=noise_for([0],907001).cuda();labels=torch.tensor([628],device='cuda')
        with torch.inference_mode(),torch.autocast('cuda',dtype=torch.bfloat16):
            # Test actual pretrained Euler/Heun parity with identical device noise.
            for method in ['euler','heun']:
                model.method=method;model.steps=3
                state=torch.cuda.get_rng_state()
                paired_noise=torch.randn_like(z)
                torch.cuda.set_rng_state(state)
                expected=model.generate(labels)
                actual=sample(model,paired_noise,labels,Configuration('parity',method,3))
                torch.testing.assert_close(actual,expected,rtol=0,atol=0)
            generated=sample(model,z,labels,Configuration('reference','heun',50))
            if not torch.isfinite(generated).all():raise ValueError('Nonfinite pretrained reference output')
        report.update(checkpoint_sha256=sha256(a.checkpoint),pretrained_parity='exact Euler/Heun at 3 steps',generated_shape=list(generated.shape))
        del generated,actual,expected,model,z,labels
    if a.mode=='metric':
        from torch_fidelity.feature_extractor_inceptionv3 import FeatureExtractorInceptionV3
        model=FeatureExtractorInceptionV3('inception-v3-compat',['2048','logits_unbiased']).cuda().eval()
        with torch.inference_mode():features=model(torch.zeros((1,3,256,256),dtype=torch.uint8,device='cuda'))
        if not all(torch.isfinite(f).all() for f in features):raise ValueError('Nonfinite metric features')
        report['metric_probe']='GPU feature extraction smoke test on zero tensor; no FID measured'
        del features,model
    torch.cuda.synchronize();torch.cuda.empty_cache()
    write_json(a.output,report)
    print(f'Completed untimed {a.mode} qualification',flush=True)

if __name__=='__main__':main()
