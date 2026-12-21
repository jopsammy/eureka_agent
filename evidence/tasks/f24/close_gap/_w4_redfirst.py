# -*- coding: utf-8 -*-
"""f24 W4+P3 红先证（两跑制）：反事实断言须红（AssertionError 如期触发）+ 正向断言须绿。

用法：python -X utf8 test_reports/f24/close_gap/_w4_redfirst.py
判据非恒真：RED 段每例都以「故意写反的期望」对真实配置断言，如期 AssertionError；
GREEN 段以 E3 正本期望断言，全部通过。任一段不符 → 退出码 1。
只读：不写任何文件。
"""
import io
import json
import os
import re
import sys

ROOT = r"D:\eureka_agent"
M5_CFG = os.path.join(ROOT, "modules", "模块5_独立评测调度", "agent_config", "GN-004", "GN-004_config.json")
K_CFG = os.path.join(os.path.expanduser("~"), ".config", "opencode", "opencode.json")
CONSUMER = os.path.join(ROOT, "modules", "模块0_核适配层", "u0_governance_consumer.py")

# 器械自检：观测动作确实发生（文件真实载入 + 计数）
m5 = json.load(open(M5_CFG, encoding="utf-8"))
kc = json.load(open(K_CFG, encoding="utf-8"))
consumer_raw = open(CONSUMER, encoding="utf-8").read()
assert len(m5["permissions"]) == 12, "器械自检失败：module5 permissions 计数异常"
assert "GN-004" in kc["agent"], "器械自检失败：runtime 缺 agent.GN-004"
print("SELF-CHECK: module5 permissions=%d / runtime GN-004 loaded / consumer mtime-size=%d" %
      (len(m5["permissions"]), len(consumer_raw)))

sys.path.insert(0, os.path.join(ROOT, "modules"))
sys.path.insert(0, os.path.join(ROOT, "modules", "模块5_独立评测调度"))
import test_s3b_e2e as e2e  # noqa: E402  真实器械（非副本）

rules = [(e["action"], e["resource"], e["effect"]) for e in m5["permissions"]]


def ev(act, resource):
    res = None
    for (a, r, eff) in rules:
        if a != act:
            continue
        rx = "^" + re.escape(r).replace(r"\*\*", ".*").replace(r"\*", ".*") + "$"
        if re.match(rx, resource):
            res = eff
    return res


def k_ev(rules_dict, resource):
    if isinstance(rules_dict, str):
        return rules_dict
    res = None
    for pat, eff in rules_dict.items():
        rx = ".*" if pat in ("*", "**") else "^" + re.escape(pat).replace(r"\*\*", ".*").replace(r"\*", ".*") + "$"
        if re.match(rx, resource):
            res = eff
    return res


rw = kc["agent"]["GN-004"]["permission"]["write"]
results = []


def red(name, fn):
    try:
        fn()
    except AssertionError:
        results.append((name, "RED-OK", "AssertionError 如期触发"))
        return
    results.append((name, "FAIL", "反事实断言未红——判据可能恒真"))


def green(name, fn):
    try:
        fn()
        results.append((name, "GREEN-OK", "正向断言通过"))
    except AssertionError as exc:
        results.append((name, "FAIL", "正向断言未过：%s" % exc))


# ---- RED 段：反事实（期望 AssertionError） ----
def _r1():
    assert ev("write", "sandbox/verify.py") == "deny", "反事实：sandbox allow 被写成 deny 期望"


def _r2():
    assert ("write", "*", "deny") in rules, "反事实：旧 write * deny 兜底断言"


def _r3():
    assert ev("write", "notes/x.md") == "deny", "反事实：旧「非 sandbox 皆拒」断言"


def _r4():
    assert "escalat" not in consumer_raw.lower(), "反事实：剥离前源码含 escalate_root（注释）"


def _r5():
    assert k_ev(rw, "sandbox/verify_x.ps1") == "deny", "反事实：runtime sandbox 写反写为 deny"


for nm, fn in (("R1 把 sandbox allow 断言写反（== deny）", _r1),
               ("R2 旧 write * deny 兜底断言", _r2),
               ("R3 旧「非 sandbox 皆拒」断言", _r3),
               ("R4 剥离前源码含注释词（strip 必要性）", _r4),
               ("R5 runtime sandbox 写反写为 deny", _r5)):
    red(nm, fn)

# ---- GREEN 段：E3 正本（期望通过） ----
def _g1():
    assert ev("write", "sandbox/verify.py") == "allow", "sandbox/** 写应 allow"


def _g2():
    assert ev("write", "sandbox/public/x") == "deny", "sandbox/public/** 写应 deny"


def _g3():
    assert ev("write", "notes/x.md") is None, "非保护路径应无规则（None）"


def _g4():
    stripped = e2e._strip_python_comments_and_docstrings(consumer_raw).lower()
    assert "escalat" not in stripped, "剥离后 consumer 不应含 escalate 词"


def _g5():
    assert k_ev(rw, "sandbox/verify_x.ps1") == "allow", "runtime sandbox/** 写应 allow"


for nm, fn in (("G1 module5 sandbox/** 写 allow", _g1),
               ("G2 module5 sandbox/public/** 写 deny", _g2),
               ("G3 module5 非保护路径无规则（None）", _g3),
               ("G4 剥离后 consumer 无 escalate 词", _g4),
               ("G5 runtime sandbox 写 allow", _g5)):
    green(nm, fn)

bad = [r for r in results if not r[1].endswith("OK")]
for nm, st, detail in results:
    print("%-46s %-8s | %s" % (nm, st, detail))
print("VERDICT:", "RED-FIRST PASS（反事实如期红 + 正向通过）" if not bad else "FAIL（有判据未达预期）")
sys.exit(1 if bad else 0)
