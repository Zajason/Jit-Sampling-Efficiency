"""Print the pilot's cost accounting without PyTorch, GPU, or checkpoint."""
import json
from pathlib import Path
from jit_pilot.accounting import expected_network_passes
root=Path(__file__).resolve().parents[1]
c=json.loads((root/'configs/pilot.json').read_text())
total=0
print('Configuration       Steps  Network passes / image')
for name in c['configurations']:
    method,steps=name.rsplit('_',1);steps=int(steps)
    passes=expected_network_passes(method,steps)
    total+=passes*c['samples']
    print(f'{name:20} {steps:4}  {passes:5}')
print(f'\n{c["samples"]} paired images x {len(c["configurations"])} configurations = {c["samples"]*len(c["configurations"])} images')
print(f'{total:,} sample-equivalent network passes for image generation, excluding warmup, timing and checks.')
extra_per_config=c['batch_size']*(c['warmup']+c['repeats']+1)
full=total+sum(expected_network_passes(name.rsplit('_',1)[0],int(name.rsplit('_',1)[1]))*extra_per_config for name in c['configurations'])
print(f'{full:,} sample-equivalent network passes including default warmup, timing and checks.')
print('No GPU results have been measured by this command.')
