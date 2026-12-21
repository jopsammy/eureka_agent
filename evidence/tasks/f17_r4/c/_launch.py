# -*- coding: utf-8 -*-
"""R3 detached 启动器：绕开 PS5.1 Start-Process 重定向卡壳。
用法：python _launch.py <logbase> <seq args...>  →  后台跑 seq，日志落 <logbase>.log/.err
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(r"d:\eureka_agent\test_reports\f17_r4\c")
logbase, seq_args = sys.argv[1], sys.argv[2:]
out = open(HERE / f"{logbase}.log", "wb")
err = open(HERE / f"{logbase}.err", "wb")
DETACHED = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
p = subprocess.Popen([sys.executable, str(HERE / "f17_r4c_seq.py")] + seq_args,
                     cwd=str(HERE), stdout=out, stderr=err,
                     stdin=subprocess.DEVNULL, creationflags=DETACHED, close_fds=True)
(HERE / f"{logbase}.pid").write_text(str(p.pid), encoding="utf-8")
print(f"launched seq pid={p.pid} args={seq_args} -> {logbase}.log")
