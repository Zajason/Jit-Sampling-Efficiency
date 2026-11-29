"""Qualify real CUDA work AND process shutdown; never report these probes as benchmarks."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from jit_pilot.lifecycle import execute_worker
from jit_pilot.provenance import ROOT,write_json


def qualify(output,checkpoint,model=True):
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    subprocess.run([sys.executable,'-m','pip','check'],check=True)
    reports=[]
    for mode in (['tensor','model','metric','health'] if model else ['health']):
        report=output/f'{mode}.json'
        command=[sys.executable,'-m','jit_pilot.preflight','--mode',mode,'--output',str(report)]
        if checkpoint:command+=['--checkpoint',str(checkpoint)]
        execute_worker(command,output/f'{mode}.log',output/f'{mode}-worker.json',report,
                       timeout=300,exit_grace=30,cwd=ROOT)
        reports.append(json.loads(report.read_text()))
    result=dict(status='healthy',probes=reports,environment=reports[0]['environment'])
    write_json(output/'qualification.json',result)
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--checkpoint',type=Path);p.add_argument('--health-only',action='store_true')
    a=p.parse_args();qualify(a.output,a.checkpoint,not a.health_only)
