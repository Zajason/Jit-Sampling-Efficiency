"""Untimed real-checkpoint smoke/count/grid checks, never quality evidence."""
import argparse
from dataclasses import asdict
from pathlib import Path
import torch
from .accounting import expected_network_passes
from .followup import load_followup
from .preflight import environment
from .provenance import ROOT, sha256, source_identity, write_json
from .samplers import Configuration, sample
from .schedules import time_grid
from .upstream import load_model, verify_source


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--checkpoint',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():raise ValueError('Probe output exists')
    plan,_=load_followup()
    if sha256(a.checkpoint)!=plan['checkpoint_sha256']:raise ValueError('Checkpoint differs')
    upstream=verify_source(ROOT/'vendor/official-jit')
    torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False;torch.backends.cudnn.benchmark=False
    model=load_model(ROOT/'vendor/official-jit',a.checkpoint,torch.device('cuda'),3.)
    from .run import noise_for
    z=noise_for([0,1,2,3],99121106).cuda();labels=torch.tensor([14,239,489,951],device='cuda')
    configs={}
    for stage in plan['stages']:
        for item in stage['configurations']:
            if item['name'] in configs and configs[item['name']]!=item:raise ValueError('Duplicate name differs')
            configs[item['name']]=item
    results={};original=model._forward_sample
    try:
        for name,item in configs.items():
            config=Configuration(**item);events=[];calls=[]
            def forward(state,t,y):
                low,high=model.cfg_interval
                events.append(dict(time=float(t.flatten()[0]),guidance_active=bool(((t<high)&((low==0)|(t>low))).all()),
                    at_or_below_lower=bool((t<=low).all())))
                return original(state,t,y)
            model._forward_sample=forward
            handle=model.net.register_forward_pre_hook(lambda *args:calls.append(1))
            try:
                with torch.inference_mode(),torch.autocast('cuda',dtype=torch.bfloat16):output=sample(model,z,labels,config)
                if not torch.isfinite(output).all():raise ValueError('Nonfinite probe: '+name)
                expected=expected_network_passes(config.method,config.steps)
                if len(calls)!=expected or len(events)*2!=expected:raise ValueError('Wrong actual count: '+name)
                results[name]=dict(configuration=asdict(config),grid_nodes=time_grid(config.steps,config.schedule_power,'cuda',config.anchor).cpu().tolist(),
                    actual_forward_calls_per_batch=len(calls),guided_velocity_evaluations=len(events),
                    evaluations_at_or_below_guidance_lower=sum(e['at_or_below_lower'] for e in events),
                    guidance_active_evaluations=sum(e['guidance_active'] for e in events),evaluations=events,finite=True)
                print('Qualified '+name,flush=True)
                del output
            finally:handle.remove()
    finally:model._forward_sample=original
    torch.cuda.synchronize()
    write_json(a.output,dict(status='complete',timed=False,benchmark_images=0,
        note='Actual pretrained CUDA smoke/count/grid checks; no FID, sampler timing or saved benchmark images.',
        checkpoint_sha256=sha256(a.checkpoint),upstream=upstream,source=source_identity(),environment=environment(),configurations=results))


if __name__=='__main__':main()
