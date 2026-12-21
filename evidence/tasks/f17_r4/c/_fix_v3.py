# -*- coding: utf-8 -*-
"""补丁 v3：seq 的 run_no 提取兼容多字符 tag（XG1 → 1；XA1 → 1；YG1 → 1）。"""
from pathlib import Path
import re

C = Path(r"d:\eureka_agent\test_reports\f17_r4\c")
q = C / "f17_r4c_seq.py"
s = q.read_text(encoding="utf-8")
old = "        run_no = tag[1:]"
new = "        run_no = re.sub(r\"[^0-9]\", \"\", tag) or \"1\""
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)
# 确保 import re（seq 顶部有 import json/os/shutil/socket/subprocess/sys/time；无 re）
if "\nimport re\n" not in s:
    s = s.replace("import os\nimport shutil", "import os\nimport re\nimport shutil", 1)
q.write_text(s, encoding="utf-8")
print("seq run_no patched; re-import present:", "\nimport re\n" in s)

# runtime_ports.json in c?
rp = C / "runtime_ports.json"
print("c/runtime_ports.json exists:", rp.exists())
if rp.exists():
    print(rp.read_text(encoding="utf-8", errors="replace")[:400])
