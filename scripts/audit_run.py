"""Verify a completed run independently of its worker process status."""
import argparse
import json
from jit_pilot.audit import audit_run
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--run',required=True);p.add_argument('--fid',action='store_true')
p.add_argument('--require-receipt',action='store_true')
a=p.parse_args();print(json.dumps(audit_run(a.run,a.fid,require_receipt=a.require_receipt),indent=2))
