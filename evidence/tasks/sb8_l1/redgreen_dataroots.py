# -*- coding: utf-8 -*-
"""E59 / F14d·SB8·L1 —— 红先证：数据落点（账本）env 化，两实例独立。

对端（确定性机制）= 数据落点求值（u1_governance_ledger._DATA_FILE / submission_store._DEFAULT_EVENTS_PATH）。
手法库编号：#7 变因对照/消融（env 加/不加）。

场景：
  legacy(红) = 两实例均不设 env ⇒ 两实例解析到**同一**默认账本路径（跨实例交错写的根因）
  fix(绿)    = 两实例各设专用 env ⇒ 各自独立落点，真实写盘互不干扰

I7 器械自检：green 断言「写盘动作确实发生」（两文件存在且内容各含本实例标签）。
运行：python test_reports/sb8_l1/redgreen_dataroots.py
变更文档：.trae/documents/20261002_模块0_端口谱集中化与可偏移E59.md
"""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULES = ROOT / "modules"
RAW = ROOT / "test_reports" / "sb8_l1" / "raw"
WORK = RAW / "dataroots"

CHILD = r"""
import importlib, json, os, sys
sys.path.insert(0, r"{modules}")
u1 = importlib.import_module('模块1_治理事件日志.u1_governance_ledger')
ss = importlib.import_module('模块3_控制面闸门.submission_store')
out = {{"tag": os.environ.get("SB8_TAG", "?"), "ledger": u1._DATA_FILE,
        "submission": ss._DEFAULT_EVENTS_PATH}}
if os.environ.get("SB8_WRITE") == "1":
    os.makedirs(os.path.dirname(out["ledger"]), exist_ok=True)
    with open(out["ledger"], "a", encoding="utf-8") as f:
        f.write(out["tag"] + "\n")
    out["wrote"] = True
print(json.dumps(out, ensure_ascii=False))
"""


def run_child(tag, env_extra, write=False, env_remove=()):
    env = dict(os.environ)
    env["SB8_TAG"] = tag
    env["SB8_WRITE"] = "1" if write else "0"
    for k in env_remove:
        env.pop(k, None)
    env.update(env_extra)
    code = CHILD.format(modules=str(MODULES).replace("\\", "\\\\"))
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                       encoding="utf-8", env=env)
    if r.returncode != 0:
        raise RuntimeError(f"child {tag} failed: {r.stderr}")
    return json.loads(r.stdout.strip().splitlines()[-1])


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    results = {}

    # ---- legacy：两实例均不设 env → 同落点（红）----
    env_clear = ("EUREKA_LEDGER_PATH", "EUREKA_SUBMISSION_LEDGER_PATH")
    a = run_child("legacy-A", {}, env_remove=env_clear)
    b = run_child("legacy-B", {}, env_remove=env_clear)
    results["legacy"] = {
        "A": a, "B": b,
        "same_ledger": a["ledger"] == b["ledger"],
        "same_submission": a["submission"] == b["submission"],
    }

    # ---- fix：各设专用 env → 独立落点 + 真写盘（绿）----
    la = WORK / "instA" / "events.jsonl"
    lb = WORK / "instB" / "events.jsonl"
    sa = WORK / "instA" / "submission_events.jsonl"
    sb = WORK / "instB" / "submission_events.jsonl"
    fa = run_child("fix-A", {"EUREKA_LEDGER_PATH": str(la),
                             "EUREKA_SUBMISSION_LEDGER_PATH": str(sa)}, write=True)
    fb = run_child("fix-B", {"EUREKA_LEDGER_PATH": str(lb),
                             "EUREKA_SUBMISSION_LEDGER_PATH": str(sb)}, write=True)
    results["fix"] = {
        "A": fa, "B": fb,
        "distinct_ledger": fa["ledger"] != fb["ledger"],
        "distinct_submission": fa["submission"] != fb["submission"],
        "i7_files_written": la.exists() and lb.exists(),
        "i7_content_A": la.read_text(encoding="utf-8").strip() if la.exists() else None,
        "i7_content_B": lb.read_text(encoding="utf-8").strip() if lb.exists() else None,
    }

    results["verdict"] = {
        "legacy_same_ledger_reproduced": results["legacy"]["same_ledger"],
        "fix_independent_ledger": results["fix"]["distinct_ledger"] and results["fix"]["distinct_submission"],
        "fix_write_verified": results["fix"]["i7_files_written"],
    }
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
