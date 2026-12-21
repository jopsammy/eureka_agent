# -*- coding: utf-8 -*-
"""F17-U1 detached 启动器（基座 = f17_r3/_launch.py）。

用法：python _launch_u1.py <logbase> <target.py> [args...]
  → 后台跑 test_reports/f17_u1/<target.py>，日志落 <logbase>.log/.err，pid 落 <logbase>.pid
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(r"d:\eureka_agent\test_reports\f17_u1")
logbase, target, rest = sys.argv[1], sys.argv[2], sys.argv[3:]
out = open(HERE / f"{logbase}.log", "wb")
err = open(HERE / f"{logbase}.err", "wb")
DETACHED = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
p = subprocess.Popen([sys.executable, str(HERE / target)] + rest,
                     cwd=str(HERE), stdout=out, stderr=err,
                     stdin=subprocess.DEVNULL, creationflags=DETACHED, close_fds=True)
(HERE / f"{logbase}.pid").write_text(str(p.pid), encoding="utf-8")
print(f"launched {target} pid={p.pid} args={rest} -> {logbase}.log")
