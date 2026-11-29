"""Bounded worker supervision. Completed files do not imply a healthy CUDA exit."""
import json
import os
from pathlib import Path
import signal
import subprocess
import time
from .provenance import write_json

class WorkerFailure(RuntimeError):pass


def execute_worker(command, log_path, receipt_path, sentinel=None, completion_key='status',
                   completion_value='complete', timeout=18000, exit_grace=45,
                   terminate_grace=5, cwd=None, env=None):
    started=time.monotonic();complete_at=None
    outcome=dict(command=list(command),artifacts_complete=False,worker_exit='running',returncode=None,
                 gpu_health_after_stage='unchecked')
    def save():
        outcome['elapsed_seconds']=time.monotonic()-started
        write_json(receipt_path,outcome)
    with Path(log_path).open('x') as log:
        process=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,cwd=cwd,env=env,start_new_session=True)
        outcome['pid']=process.pid;save()
        while True:
            if sentinel and Path(sentinel).exists():
                try:
                    result=json.loads(Path(sentinel).read_text())
                    outcome['artifacts_complete']=completion_key in result if completion_value is None else result.get(completion_key)==completion_value
                except (OSError,json.JSONDecodeError):pass
            if outcome['artifacts_complete'] and complete_at is None:complete_at=time.monotonic()
            code=process.poll()
            if code is not None:
                outcome.update(returncode=code,worker_exit='clean' if code==0 else 'error');save()
                if code or (sentinel and not outcome['artifacts_complete']):
                    raise WorkerFailure(f'Worker failed or artifacts incomplete; see {log_path}')
                return outcome
            timed_out=time.monotonic()-started>timeout
            stuck_exit=complete_at is not None and time.monotonic()-complete_at>exit_grace
            if timed_out or stuck_exit:
                outcome.update(worker_exit='timed_out',reason='shutdown' if stuck_exit else 'wall_timeout')
                try:os.killpg(process.pid,signal.SIGTERM)
                except ProcessLookupError:pass
                try:process.wait(timeout=terminate_grace)
                except subprocess.TimeoutExpired:
                    try:os.killpg(process.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                    try:process.wait(timeout=terminate_grace)
                    except subprocess.TimeoutExpired:outcome['kernel_wait_suspected']=True
                outcome['returncode']=process.poll();save()
                raise WorkerFailure(f'Worker timed out; artifacts preserved, next GPU stage blocked. See {receipt_path}')
            time.sleep(.1)
