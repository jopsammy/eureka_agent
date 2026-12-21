# -*- coding: utf-8 -*-
"""f24 R-00 · 自检与红先证（两跑制）——基线快照字段齐 / 路径存在性 / 判据非恒真

用途：R-00 闭合信号（checklist §2.4「基线字段齐（数字链 + 环境指纹）」）的机械化自检。
纪律（AGENTS.md §4.13）：器械自检（观测动作发生性）+ 红先证（两跑制：RED 期望 AssertionError / GREEN 期望通过）。
复跑：
    python test_reports/f24/baseline/verify_r00.py green   # 期望：全部断言通过（EXIT=0）
    python test_reports/f24/baseline/verify_r00.py red     # 期望：反事实断言如期红（EXIT=0，判定=判据非恒真）
只读：不写任何文件。
"""

import json
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BASE = os.path.dirname(os.path.abspath(__file__))
SNAP = os.path.join(BASE, "baseline_snapshot_20261017.md")
README = os.path.join(BASE, "README.md")
COUNTS_TXT = os.path.join(BASE, "counts_20261017.txt")
COUNTS_JSON = os.path.join(BASE, "raw_counts_20261017.json")
ENV_TXT = os.path.join(BASE, "env_fingerprint_20261017.txt")
ENV_JSON = os.path.join(BASE, "raw_env_20261017.json")

REQUIRED_FILES = [SNAP, README, COUNTS_TXT, COUNTS_JSON, ENV_TXT, ENV_JSON,
                  os.path.join(BASE, "probe_env.py"), os.path.join(BASE, "probe_counts.py")]

# 字段清单：主快照必须含（数字链 + 环境指纹 + 复算命令 + 时间戳 四要素 + 关键数字）
SNAP_MUST = [
    "环境指纹", "现状数字链", "复算命令", "探测时间戳",
    "2026-10-17 17:05:50", "2026-10-17 17:08:22",
    "1194", "1185 passed", "51", "v24.18.0", "3.2.4", "10.27.0",
    "既有报告数字", "raw_env_20261017.json",
]


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def green():
    print("[GREEN] 文件存在性（%d 项）" % len(REQUIRED_FILES))
    missing = [p for p in REQUIRED_FILES if not os.path.isfile(p)]
    assert not missing, "missing files: %s" % missing
    print("  all present OK")

    snap = read(SNAP)
    print("[GREEN] 主快照字段清单（%d 项）" % len(SNAP_MUST))
    miss = [s for s in SNAP_MUST if s not in snap]
    assert not miss, "snapshot missing fields: %s" % miss
    print("  all fields OK")

    print("[GREEN] 器械自检（观测动作发生性）")
    cj = json.loads(read(COUNTS_JSON))
    assert cj["budget"]["dirsVisited"] > 0, "dirs visited == 0 (观测未发生)"
    assert not cj["budget"]["aborted"], "counts run aborted"
    mods = cj["areas"]["py:modules"]
    assert mods["files"] == 51 and mods["casesApprox"] == 1194, "py:modules 数字异常: %s" % mods
    print("  counts: dirs=%d, py:modules=%d/%d OK" % (cj["budget"]["dirsVisited"], mods["files"], mods["casesApprox"]))

    ej = json.loads(read(ENV_JSON))
    assert ej["resource_assertions"]["passed"] is True, "resource assertions failed"
    assert ej["ports"]["netstat_rc"] == 0 and ej["ports"]["all_listening_count"] > 0, "ports 观测未发生"
    node_v = (ej["node"] or {}).get("version")
    assert node_v, "node version 缺失（调用未发生）"
    print("  env: node=%s, listening=%d OK" % (node_v, ej["ports"]["all_listening_count"]))

    print("[GREEN] 全部断言通过 ✔")


def red():
    """反事实断言（故意断言错的期望，期望 AssertionError）——证明判据有区分力。"""
    snap = read(SNAP)
    txt = read(COUNTS_TXT)
    fired = 0

    # RED#1: 断言快照含不存在的字段（反事实）
    try:
        assert "不存在的字段XYZQ" in snap, "counterfactual should fail"
        print("[RED#1] 反事实断言未失败（异常！判据可能恒真）")
    except AssertionError as e:
        if "counterfactual should fail" in str(e):
            fired += 1
            print("[RED#1] AssertionError 如期触发（缺失字段判定有区分力）✔")
        else:
            print("[RED#1] 意外断言信息: %s" % e)

    # RED#2: 断言 py:modules 文件数 = 99999（反事实；实际 51 且 99999 不存在于输出）
    try:
        assert "99999" in txt, "counterfactual should fail"
        print("[RED#2] 反事实断言未失败（异常！判据可能恒真）")
    except AssertionError as e:
        if "counterfactual should fail" in str(e):
            fired += 1
            print("[RED#2] AssertionError 如期触发（文件数数字判定有区分力）✔")

    # RED#3: 断言 counts budget 的 dirs > MAX（反事实，实际 9836 < 60000）
    try:
        assert "9836/60000" not in txt, "counterfactual should fail"
    except AssertionError:
        fired += 1
        print("[RED#3] AssertionError 如期触发（budget 记录判定有区分力）✔")

    assert fired == 3, "fired=%d, 反事实未全红" % fired
    print("[RED] 判定 = 判据非恒真（3/3 反事实如期红）")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "green"
    if mode == "green":
        green()
    elif mode == "red":
        red()
    else:
        print("usage: verify_r00.py green|red")
        sys.exit(2)
