import os
import subprocess
import sys

ROOT = r'D:\eureka_agent'
BASE = os.path.join(ROOT, r'test_reports\r17_rerun_v4_20261122\_yield3')
OUT = os.path.join(BASE, 'n21v15.out.log')
ERR = os.path.join(BASE, 'n21v15.err.log')
RUNNER = os.path.join(ROOT, r'test_reports\r17_rerun_v4_20261122\_harness\run_r17_root_n21_v4.py')

fo = open(OUT, 'w', encoding='utf-8', buffering=1)
fe = open(ERR, 'w', encoding='utf-8', buffering=1)
flags = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
p = subprocess.Popen(
    [sys.executable, '-u', RUNNER,
     '--batch-name', 'R17_ROOT_N21V15', '--max-attempts', '60', '--max-segments', '8'],
    cwd=ROOT, stdout=fo, stderr=fe, creationflags=flags, close_fds=True)
with open(os.path.join(BASE, 'n21v15.pid'), 'w', encoding='ascii') as fh:
    fh.write(str(p.pid))
print('spawned', p.pid)
