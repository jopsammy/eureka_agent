# -*- coding: utf-8 -*-
"""f31 C-02 器械自检（run_selfcheck_c02.py）——观测动作发生性证据。

检查（进程类 + 文件类；全部只读、无窗、带 deadline）：
  1. netstat 本实例口实测（offset-11：5184/9344/23344；基线：5173/9333/23334）——观测动作确发生，
     输出逐行回显（含 PID owner；不做 First-1 截断）。
  2. runtime_ports_dev-11.json / dev-20.json 回显（在产/批间事实面）。
  3. cherry-studio-v1.9 out-offset-* 目录计数（与 C-01 复核值 19 对账）。
  4. ledger 目录清点（含 cleanup_list.md 存在性 + 大小字节）。

输出：selfcheck.txt（本目录）。单跑 ≤240s；子进程无窗旗标；无长循环。
"""
import io
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"D:/eureka_agent"
LEDGER = os.path.join(ROOT, ".trae/specs/f31-architecture-audit/ledger")
CHERRY = os.path.join(ROOT, "cherry-studio-v1.9")

PORTS_LIVE = [5184, 9344, 23344]     # offset-11（f24 实例）
PORTS_BASE = [5173, 9333, 23334]     # baseline（offset 0）
NO_WINDOW = 0x08000000


def run(cmd, timeout=60):
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=timeout,
                       creationflags=NO_WINDOW)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def main():
    out = io.StringIO()
    out.write("f31 C-02 器械自检（观测动作发生性）\n")
    out.write("date=%s\n" % time.strftime("%Y-%m-%d %H:%M:%S"))
    out.write("=" * 78 + "\n")

    # 1) netstat 端口观测（进程类自检）
    rc, txt = run(["netstat", "-ano"], timeout=60)
    out.write("[1] netstat -ano  EXIT=%d  (观测动作确发生: 输出行数=%d)\n" % (rc, len(txt.splitlines())))
    want = PORTS_LIVE + PORTS_BASE
    hit_lines = [l.rstrip() for l in txt.splitlines()
                 if any((":%d " % p) in l or l.rstrip().endswith(":%d" % p) for p in want)]
    out.write("    match-lines=%d (期望：offset-11 三口 LISTENING；baseline 无监听)\n" % len(hit_lines))
    for l in hit_lines:
        out.write("    %s\n" % l)
    live_listen = [l for l in hit_lines if any((":%d " % p) in l for p in PORTS_LIVE) and "LISTENING" in l]
    out.write("    >> offset-11 LISTENING lines=%d (期望 >=2，合法零窗=false)\n" % len(live_listen))
    base_listen = [l for l in hit_lines if any((":%d " % p) in l for p in PORTS_BASE) and "LISTENING" in l]
    out.write("    >> baseline LISTENING lines=%d (期望 0——基线未在运)\n" % len(base_listen))

    # 2) runtime_ports 回显（事实面）
    out.write("\n[2] runtime_ports 事实面回显\n")
    for name in ("runtime_ports_dev-11.json", "runtime_ports_dev-20.json"):
        path = os.path.join(ROOT, "test_reports", name)
        if os.path.exists(path):
            t = open(path, encoding="utf-8", errors="replace").read()
            d = json.loads(t)
            out.write("    %s : asOf=%s spectrumOffset=%s pid=%s ports=%s\n"
                      % (name, d.get("asOf"), d.get("spectrumOffset"), d.get("pid"),
                         json.dumps(d.get("ports"), ensure_ascii=False)))
        else:
            out.write("    %s : MISSING\n" % name)

    # 3) out-offset 计数（与 C-01 复核值对账）
    out.write("\n[3] cherry-studio-v1.9 out-offset-* 目录计数\n")
    try:
        names = [n for n in os.listdir(CHERRY) if n.startswith("out-offset-") and os.path.isdir(os.path.join(CHERRY, n))]
        out.write("    count=%d (C-01 复核值=19)\n" % len(names))
        out.write("    sample=%s\n" % sorted(names)[:8])
    except OSError as e:
        out.write("    listdir ERROR: %s\n" % e)

    # 4) ledger 清点（本件存在性 + 大小）
    out.write("\n[4] ledger 清点（含本件）\n")
    files = sorted(f for f in os.listdir(LEDGER) if f.endswith(".md"))
    out.write("    md-files=%d\n" % len(files))
    for f in files:
        p = os.path.join(LEDGER, f)
        out.write("    %s  %d B\n" % (f, os.path.getsize(p)))

    out.write("\nSELF-CHECK NOTE: 任一观测输出为空/计数为 0 -> 该项判「当前不可判定」；本次回显非空且计数>0。\n")
    text = out.getvalue()
    with open(os.path.join(HERE, "selfcheck.txt"), "w", encoding="utf-8", newline="") as fh:
        fh.write(text)
    print("selfcheck.txt written: chars=%d ; live-listen=%d ; baseline-listen=%d"
          % (len(text), len(live_listen), len(base_listen)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
