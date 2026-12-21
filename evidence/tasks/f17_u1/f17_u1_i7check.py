# -*- coding: utf-8 -*-
"""F17-U1 I7 共享栈零触碰检查器（跑前/跑中/跑后三点）。

口径：对基线 _i7_shared_pids.json 中的五个共享口（5173/9333/8770/23334/4096）
逐口取全部 LISTENING owner PID（双栈全 owner 去重，禁 First 1——AGENTS.md §4.13 器械自检），
与基线逐口比对；一致 = GREEN，任一漂移 = RED（并列出实值）。
附加：列出 8772~8779（本支线自管口候选段）的占用状态，供自管桥选口留痕。

用法：python f17_u1_i7check.py <label>   # label ∈ {pre, mid, post}
"""
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(r"d:\eureka_agent\test_reports\f17_u1")
BASE = json.loads((HERE / "_i7_shared_pids.json").read_text(encoding="utf-8"))
PORTS = ["5173", "9333", "8770", "23334", "4096"]
LOG = HERE / "i7_checks.log"


def owners_of(port):
    try:
        r = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=20)
    except Exception:  # noqa: BLE001
        return None
    pids = set()
    for line in (r.stdout or "").splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[3] == "LISTENING":
            addr = parts[1]
            if ":" in addr and addr.rsplit(":", 1)[-1] == str(port):
                pids.add(parts[4])
    return sorted(pids)


def main():
    label = sys.argv[1] if len(sys.argv) > 1 else "adhoc"
    lines = [f"=== I7 check [{label}] {datetime.now().isoformat(timespec='seconds')} ==="]
    ok = True
    for p in PORTS:
        now = owners_of(p)
        exp = [str(BASE.get(p))]
        match = now == exp or (now == [] and BASE.get(p) == "")
        if not match:
            ok = False
            lines.append(f"  {p}: RED exp={exp} got={now}")
        else:
            lines.append(f"  {p}: ok owner={now}")
    own_ports = {}
    for p in range(8772, 8780):
        own_ports[p] = owners_of(p)
    lines.append(f"  own-range 8772-8779: {json.dumps(own_ports)}")
    lines.append(f"  verdict: {'GREEN' if ok else 'RED'}")
    text = "\n".join(lines)
    print(text)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(text + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
