# -*- coding: utf-8 -*-
"""F17 R4C I7 共享栈零触碰检查（timeline append；含本实例自有进程面）。
用法：python f17_r4c_i7check.py <phase-tag>
"""
import io
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(r"d:\eureka_agent\test_reports\f17_r5")
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

# 共享栈（只观测，绝不 kill）：vite 5173 / cdp 9333 / 共享桥 8770 / 共享 api 23334 /
# 共享核 4096 / 他支线桥 8771
SHARED = ["5173", "9333", "8770", "23334", "4096", "8771"]
# 本实例面（可自有可回收）：桥 8796/8806 + 谱段实例口（B6：8777 弃用，改 8796 避跨支线误杀）
OWN = ["8796", "8806", "5175", "9334", "23335", "4097", "4098", "4099"]


def owners():
    out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,
                         encoding="utf-8", errors="replace").stdout
    m = {}
    for line in out.splitlines():
        p = line.split()
        if len(p) >= 5 and p[3] == "LISTENING":
            port = p[1].rsplit(":", 1)[-1]
            m.setdefault(port, set()).add(p[4])
    return {k: sorted(v) for k, v in m.items()}


def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else "adhoc"
    o = owners()
    rec = {"ts": datetime.now().isoformat(timespec="seconds"), "phase": tag,
           "shared": {p: o.get(p, []) for p in SHARED},
           "own": {p: o.get(p, []) for p in OWN}}
    with open(HERE / "i7_checks.log", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(json.dumps(rec, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
