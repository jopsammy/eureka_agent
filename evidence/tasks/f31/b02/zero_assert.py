#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""零引用判据两跑断言器（红先证 (ii) 专用；非扫描脚本——引用检索经 E12 单点 scan）。

用法：
  python test_reports/f31/b02/zero_assert.py --pattern <P> --roots <...> --expect zero|nonzero --out <scan_out.txt>

行为：以无窗子进程调用 E12 单点 `f31_tools.py scan`，解析其 FILES_SCANNED / MATCHES_TOTAL，
按 --expect 断言：
  --expect zero    -> assert MATCHES_TOTAL == 0
  --expect nonzero -> assert MATCHES_TOTAL > 0
断言失败即抛 AssertionError（进程退出码非 0）。
用途：RED 跑 = 对已知有引用符号做「期望零命中」反事实断言（必须红）；
      GREEN 跑 = 对真实零引用候选做正向断言（必须绿）。
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

TOOL = Path(__file__).resolve().parents[1] / "tools" / "f31_tools.py"
REPO = Path(__file__).resolve().parents[3]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pattern", required=True)
    ap.add_argument("--roots", nargs="+", required=True)
    ap.add_argument("--expect", choices=["zero", "nonzero"], required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    cmd = [
        sys.executable, str(TOOL), "scan",
        "--pattern", args.pattern,
        "--roots", *args.roots,
        "--deadline", "120",
        "--out", args.out,
    ]
    r = subprocess.run(
        cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=240, creationflags=0x08000000 if sys.platform == "win32" else 0,
    )
    out_text = r.stdout or ""
    print("SCAN_CMD: %s" % " ".join(cmd))
    print("SCAN_EXIT=%d" % r.returncode)
    m_scan = re.search(r"FILES_SCANNED=(\d+)", out_text)
    m_total = re.search(r"MATCHES_TOTAL=(\d+)", out_text)
    assert m_scan, "scan output missing FILES_SCANNED (observation did not happen)"
    files_scanned = int(m_scan.group(1))
    total = int(m_total.group(1)) if m_total else None
    assert total is not None, "scan output missing MATCHES_TOTAL"
    print("FILES_SCANNED=%d" % files_scanned)
    print("MATCHES_TOTAL=%d" % total)
    print("EXPECT=%s" % args.expect)
    if args.expect == "zero":
        assert total == 0, "zero-expectation violated: MATCHES_TOTAL=%d (nonzero)" % total
        print("ASSERT_PASS: MATCHES_TOTAL == 0")
    else:
        assert total > 0, "nonzero-expectation violated: MATCHES_TOTAL=0"
        print("ASSERT_PASS: MATCHES_TOTAL > 0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
