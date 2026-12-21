#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B-02 命令记录器（观测动作留痕；非扫描脚本——引用扫描一律经 E12 单点 f31_tools.py）。

用法：
  python test_reports/f31/b02/run_record.py --out <out.txt> -- <cmd...>

行为：以无窗旗标（creationflags=0x08000000）+ 超时（默认 240s）拉起子进程，
将 CMD / EXIT / ---- / stdout / stderr 写入 out（UTF-8），并打印简短回执。
护栏：单次运行 <= 240s；禁无界循环；只写 --out 指定文件。
"""
import argparse
import subprocess
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--timeout", type=float, default=240.0)
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    args = ap.parse_args()
    cmd = args.cmd
    if cmd and cmd[0] == "--":
        cmd = cmd[1:]
    if not cmd:
        print("no command given")
        return 2
    rec = ["CMD: " + " ".join(cmd), ""]
    try:
        r = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=args.timeout,
            creationflags=0x08000000 if sys.platform == "win32" else 0,
        )
        rec[1] = "EXIT=%d" % r.returncode
        rec.append("----")
        rec.append(r.stdout or "")
        if r.stderr:
            rec.append("---- STDERR ----")
            rec.append(r.stderr)
        exit_code = r.returncode
    except subprocess.TimeoutExpired as e:
        rec[1] = "EXIT=TIMEOUT(%ss)" % args.timeout
        rec.append("----")
        rec.append((e.stdout or "") if isinstance(e.stdout, str) else "")
        rec.append("TIMEOUT: killed")
        exit_code = 124
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(rec) + "\n", encoding="utf-8")
    print("recorded: %s" % out)
    print(rec[1])
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
