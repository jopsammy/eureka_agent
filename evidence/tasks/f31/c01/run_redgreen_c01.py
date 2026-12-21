# -*- coding: utf-8 -*-
"""f31 C-01 红先证两跑制 runner（run_redgreen_c01.py）。

RED（反事实，必须 AssertionError）：
  red1 = 预删一条裁定（C01-001 行裁定列置空）        → 期望 FAIL[CHECK-b]
  red2 = 删一行（移除 C01-039 行）                    → 期望 FAIL[CHECK-a]
  red3 = 注入悬置词（文件尾追加含词面行）             → 期望 FAIL[CHECK-e]
GREEN（正向，必须全过）：
  原 reconcile 原件 → 期望 ALL CHECKS PASS

记录：red.txt / green.txt（命令 + 退出码 + 关键输出）。fixture 落本目录（写面内）。
"""
import io
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"D:/eureka_agent"
RECONCILE = os.path.join(ROOT, ".trae/specs/f31-architecture-audit/ledger/reconcile_C01.md")
LEDGER = os.path.join(ROOT, ".trae/specs/f31-architecture-audit/ledger")
INVENTORY = os.path.join(HERE, "c01_inventory.json")
ASSERT = os.path.join(HERE, "assert_c01.py")

BAN1 = "\u672a\u5f52\u56e0"
BAN2 = "\u5f85\u5b9a"


def w(path, text):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def run_assert(reconcile_path):
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    p = subprocess.run(
        [sys.executable, ASSERT, "--reconcile", reconcile_path,
         "--inventory", INVENTORY, "--ledger", LEDGER],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        env=env, timeout=120)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def tail(t, n=14):
    ls = [l for l in t.strip().splitlines()]
    return "\n".join(ls[-n:])


def main():
    src = open(RECONCILE, encoding="utf-8").read()
    lines = src.splitlines()

    # --- RED-1: 预删一条裁定（C01-001 裁定列置空） ---
    out1 = []
    done1 = False
    for l in lines:
        if (not done1) and re.match(r"^\| C01-001 \|", l):
            cells = [c.strip() for c in l.strip().strip("|").split("|")]
            assert len(cells) == 8
            cells[4] = ""
            out1.append("| " + " | ".join(cells) + " |")
            done1 = True
        else:
            out1.append(l)
    assert done1, "C01-001 row not found"
    f1 = os.path.join(HERE, "fixture_red1.md")
    w(f1, "\n".join(out1) + "\n")

    # --- RED-2: 删一行（移除 C01-039 行） ---
    out2 = [l for l in lines if not re.match(r"^\| C01-039 \|", l)]
    assert len(out2) == len(lines) - 1, "C01-039 row not found"
    f2 = os.path.join(HERE, "fixture_red2.md")
    w(f2, "\n".join(out2) + "\n")

    # --- RED-3: 注入悬置词（文件尾追加词面行） ---
    out3 = src + "\n<!-- RED-INJECT: " + BAN1 + " " + BAN2 + " -->\n"
    f3 = os.path.join(HERE, "fixture_red3.md")
    w(f3, out3)

    cases = [
        ("RED-1 预删一条裁定（C01-001 裁定置空）", f1, "FAIL[CHECK-b]"),
        ("RED-2 删一行（移除 C01-039）", f2, "FAIL[CHECK-a]"),
        ("RED-3 注入悬置词（文末追加）", f3, "FAIL[CHECK-e]"),
    ]

    red = []
    red.append("f31 C-01 红先证 RED（反事实——必须 AssertionError）")
    red.append("date=%s" % time.strftime("%Y-%m-%d %H:%M:%S"))
    red.append("=" * 78)
    all_ok = True
    for name, fx, expect in cases:
        rc, out = run_assert(fx)
        got_assertion = "AssertionError" in out
        got_label = expect in out
        ok = (rc != 0) and got_assertion and got_label
        all_ok = all_ok and ok
        red.append("## %s" % name)
        red.append("CMD = %s assert_c01.py --reconcile %s" % (sys.executable, os.path.basename(fx)))
        red.append("EXIT = %d ; AssertionError=%s ; expected-label(%s)=%s ; VERDICT=%s"
                   % (rc, got_assertion, expect, got_label, "RED-OK" if ok else "MISMATCH"))
        red.append("--- output (tail) ---")
        red.append(tail(out))
        red.append("")
    red.append("RED SUMMARY: %s" % ("ALL RED AS EXPECTED (3/3)" if all_ok else "MISMATCH PRESENT"))
    w(os.path.join(HERE, "red.txt"), "\n".join(red) + "\n")

    # --- GREEN: 原件 ---
    rc, out = run_assert(RECONCILE)
    green_ok = (rc == 0) and ("ALL CHECKS PASS" in out)
    green = []
    green.append("f31 C-01 红先证 GREEN（原件——必须全过）")
    green.append("date=%s" % time.strftime("%Y-%m-%d %H:%M:%S"))
    green.append("CMD = %s assert_c01.py --reconcile %s" % (sys.executable, RECONCILE))
    green.append("EXIT = %d ; VERDICT = %s" % (rc, "GREEN-OK" if green_ok else "MISMATCH"))
    green.append("--- output ---")
    green.append(out.strip())
    w(os.path.join(HERE, "green.txt"), "\n".join(green) + "\n")

    print("RED: %s" % ("3/3 as expected" if all_ok else "MISMATCH — see red.txt"))
    print("GREEN: %s" % ("pass" if green_ok else "MISMATCH — see green.txt"))
    return 0 if (all_ok and green_ok) else 1


if __name__ == "__main__":
    sys.exit(main())
