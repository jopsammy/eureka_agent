# -*- coding: utf-8 -*-
"""f31 C-02 红先证两跑制 runner（run_redgreen_c02.py）。

RED（反事实，必须 AssertionError）：
  red1 = 预删一行闸门列（C02-001 闸门置空）        → 期望 FAIL[CHECK-b]
  red2 = 删一行（移除 C02-058）                     → 期望 FAIL[CHECK-a]
  red3 = 预删一行协调边界（C02-002 协调边界置空）   → 期望 FAIL[CHECK-c]
  red4 = 篡改一行走向（C02-004 → 保留）             → 期望 FAIL[CHECK-d]
  red5 = 注入禁词（文件尾追加词面行）               → 期望 FAIL[CHECK-e]
GREEN（正向，必须全过）：
  原 cleanup_list 原件 → 期望 ALL CHECKS PASS

记录：red.txt / green.txt（命令 + 退出码 + 关键输出）。fixture 落本目录（写面内）。
"""
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"D:/eureka_agent"
CLEANUP = os.path.join(ROOT, ".trae/specs/f31-architecture-audit/ledger/cleanup_list.md")
LEDGER = os.path.join(ROOT, ".trae/specs/f31-architecture-audit/ledger")
ASSERT = os.path.join(HERE, "assert_c02.py")

BAN1 = "\u672a\u5f52\u56e0"
BAN2 = "\u5f85\u5b9a"


def w(path, text):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def run_assert(cleanup_path):
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    p = subprocess.run(
        [sys.executable, ASSERT, "--cleanup", cleanup_path, "--ledger", LEDGER],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        env=env, timeout=120)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def tail(t, n=14):
    ls = [l for l in t.strip().splitlines()]
    return "\n".join(ls[-n:])


def set_cell(line, col, value):
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    cells[col] = value
    return "| " + " | ".join(cells) + " |"


def main():
    src = open(CLEANUP, encoding="utf-8").read()
    lines = src.splitlines()

    # --- RED-1: 预删一行闸门列（C02-001 闸门列置空） ---
    out1, done1 = [], False
    for l in lines:
        if (not done1) and re.match(r"^\| C02-001 \|", l):
            out1.append(set_cell(l, 7, ""))
            done1 = True
        else:
            out1.append(l)
    assert done1, "C02-001 row not found"
    f1 = os.path.join(HERE, "fixture_red1.md")
    w(f1, "\n".join(out1) + "\n")

    # --- RED-2: 删一行（移除 C02-058 行） ---
    out2 = [l for l in lines if not re.match(r"^\| C02-058 \|", l)]
    assert len(out2) == len(lines) - 1, "C02-058 row not found"
    f2 = os.path.join(HERE, "fixture_red2.md")
    w(f2, "\n".join(out2) + "\n")

    # --- RED-3: 预删一行协调边界（C02-002 协调边界列置空） ---
    out3, done3 = [], False
    for l in lines:
        if (not done3) and re.match(r"^\| C02-002 \|", l):
            out3.append(set_cell(l, 8, ""))
            done3 = True
        else:
            out3.append(l)
    assert done3, "C02-002 row not found"
    f3 = os.path.join(HERE, "fixture_red3.md")
    w(f3, "\n".join(out3) + "\n")

    # --- RED-4: 篡改一行走向（C02-004 → 保留） ---
    out4, done4 = [], False
    for l in lines:
        if (not done4) and re.match(r"^\| C02-004 \|", l):
            out4.append(set_cell(l, 9, "\u4fdd\u7559"))
            done4 = True
        else:
            out4.append(l)
    assert done4, "C02-004 row not found"
    f4 = os.path.join(HERE, "fixture_red4.md")
    w(f4, "\n".join(out4) + "\n")

    # --- RED-5: 注入禁词（文件尾追加词面行） ---
    out5 = src + "\n<!-- RED-INJECT: " + BAN1 + " " + BAN2 + " -->\n"
    f5 = os.path.join(HERE, "fixture_red5.md")
    w(f5, out5)

    cases = [
        ("RED-1 预删一行闸门列（C02-001 闸门置空）", f1, "FAIL[CHECK-b]"),
        ("RED-2 删一行（移除 C02-058）", f2, "FAIL[CHECK-a]"),
        ("RED-3 预删一行协调边界（C02-002 置空）", f3, "FAIL[CHECK-c]"),
        ("RED-4 篡改一行走向（C02-004 → 保留）", f4, "FAIL[CHECK-d]"),
        ("RED-5 注入禁词（文末追加）", f5, "FAIL[CHECK-e]"),
    ]

    red = []
    red.append("f31 C-02 红先证 RED（反事实——必须 AssertionError）")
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
        red.append("CMD = %s assert_c02.py --cleanup %s" % (sys.executable, os.path.basename(fx)))
        red.append("EXIT = %d ; AssertionError=%s ; expected-label(%s)=%s ; VERDICT=%s"
                   % (rc, got_assertion, expect, got_label, "RED-OK" if ok else "MISMATCH"))
        red.append("--- output (tail) ---")
        red.append(tail(out))
        red.append("")
    red.append("RED SUMMARY: %s" % ("ALL RED AS EXPECTED (5/5)" if all_ok else "MISMATCH PRESENT"))
    w(os.path.join(HERE, "red.txt"), "\n".join(red) + "\n")

    # --- GREEN: 原件 ---
    rc, out = run_assert(CLEANUP)
    green_ok = (rc == 0) and ("ALL CHECKS PASS" in out)
    green = []
    green.append("f31 C-02 红先证 GREEN（原件——必须全过）")
    green.append("date=%s" % time.strftime("%Y-%m-%d %H:%M:%S"))
    green.append("CMD = %s assert_c02.py --cleanup %s" % (sys.executable, CLEANUP))
    green.append("EXIT = %d ; VERDICT = %s" % (rc, "GREEN-OK" if green_ok else "MISMATCH"))
    green.append("--- output ---")
    green.append(out.strip())
    w(os.path.join(HERE, "green.txt"), "\n".join(green) + "\n")

    print("RED: %s" % ("5/5 as expected" if all_ok else "MISMATCH — see red.txt"))
    print("GREEN: %s" % ("pass" if green_ok else "MISMATCH — see green.txt"))
    return 0 if (all_ok and green_ok) else 1


if __name__ == "__main__":
    sys.exit(main())
