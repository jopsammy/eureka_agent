# -*- coding: utf-8 -*-
"""F17 clump 刺探轮 I7 触摸点检查（d/ 版；自 c/f17_r4c_i7check.py 最小改造）。

只观测不 kill。共享栈 = 5173/9333/8770/23334/4096/8771（四时点 pid 须恒定）；
自有面 = 刺探实例可用口段（5174/9334/23335/4097~4099 + 桥候选 8772~8779）。
用法：python d_d_i7check.py <phase-tag>
"""
import io
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(r"d:\eureka_agent\test_reports\f17_r4\d")
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

SHARED = ["5173", "9333", "8770", "23334", "4096", "8771"]
OWN = ["5174", "9334", "23335", "4097", "4098", "4099",
       "8772", "8773", "8774", "8775", "8776", "8777", "8778", "8779"]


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
