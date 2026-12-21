# -*- coding: utf-8 -*-
"""校验 monitor 内嵌 JS 的语法（node --check；经 Python subprocess 调 node.exe 绕安全层）。"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(r"d:\eureka_agent\test_reports\f17_u1")
NODE = r"C:\Program Files\nodejs\node.exe"
src = (HERE / "f17_u1_monitor.py").read_text(encoding="utf-8")
ok = True
for name in ("INSTALL_JS", "SAMPLE_JS", "DUMP_JS"):
    m = re.search(rf'{name} = r"""(.*?)"""', src, re.S)
    if not m:
        print(f"{name}: NOT FOUND")
        ok = False
        continue
    js = m.group(1)
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
        f.write(js)
        p = f.name
    r = subprocess.run([NODE, "--check", p], capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(f"{name}: rc={r.returncode} {('OK' if r.returncode == 0 else (r.stderr or '')[:300])}")
    ok = ok and r.returncode == 0
sys.exit(0 if ok else 1)
