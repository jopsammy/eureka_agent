# -*- coding: utf-8 -*-
"""C 面就绪检查（只读）—— REMINDER-C-START 的机械触发判据

用法:  python c_ready_check.py
输出:  三锁逐条 PASS/FAIL/UNDECIDABLE + 结论（READY_TO_REMIND / NOT_YET）+ JSON 落盘
纪律:  只读；不起进程；不改任何文件（除本脚本产出的 JSON 证据）
"""
import json, os, re, sys
from datetime import datetime, timezone, timedelta

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = r"D:\eureka_agent"
B1 = os.path.join(ROOT, "test_reports", "f702", "b", "b1")
B3 = os.path.join(ROOT, "test_reports", "f702", "b", "b3")
BASELINE = os.path.join(B1, "SAFETY_VALVE_BASELINE.md")
OUT_DIR = os.path.join(ROOT, "test_reports", "f702", "gate")
C_WRITE = [
    os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "session", "builtin_tools.py"),
    os.path.join(ROOT, "modules", "模块0_核适配层", "u0_subagent_batch.py"),
    os.path.join(ROOT, "modules", "模块0_核适配层", "u0_task_subagent_synthesizer.py"),
    os.path.join(ROOT, "modules", "模块0_核适配层", "u0_capability_ledger.py"),
]
GATE_OPEN = "2026-11-25T20:09:11"   # 锚点 gen2 固定时刻（门开留痕）


def walk_files(d):
    out = []
    if not os.path.isdir(d):
        return out
    for base, _, names in os.walk(d):
        for n in names:
            out.append(os.path.join(base, n))
    return out


def find_verdicts(d):
    hits = []
    for p in walk_files(d):
        low = os.path.basename(p).lower()
        if low in ("verdict.md", "verdict.json", "result.json", "summary.json"):
            hits.append(p)
    return hits


def read(p):
    try:
        with open(p, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    except Exception:
        return ""


def check_lock1():
    r = {"lock": "L1-B1-SAFETY-VALVE", "state": "FAIL", "detail": []}
    if not os.path.isdir(B1):
        r["detail"].append("b1 目录不存在")
        return r
    if not os.path.isfile(BASELINE):
        r["detail"].append("SAFETY_VALVE_BASELINE.md 未落盘")
    else:
        t = read(BASELINE)
        r["detail"].append("baseline_present=True")
        body = t.split("## 二")[1] if "## 二" in t else t
        filled = ("___" not in body[:3000]) and ("sv-baseline-v" in t)
        r["detail"].append("baseline_filled=%s" % ("YES" if filled else "NO(模板占位未填)"))
        for v in ("V1", "V2", "V3", "V4"):
            m = re.search(r"\|\s*" + v + r"\s*\|.*?\|\s*(PASS|FAIL|UNDECIDED)\s*\|\s*$", t, re.M)
            r["detail"].append("%s=%s" % (v, m.group(1) if m else "NOT_FOUND"))
    vs = find_verdicts(B1)
    r["detail"].append("verdict_files=%d" % len(vs))
    ok_baseline = os.path.isfile(BASELINE) and all(
        ("%s=PASS" % v) in " ".join(r["detail"]) for v in ("V1", "V2", "V3", "V4"))
    if ok_baseline and vs:
        r["state"] = "PASS"
    elif os.path.isdir(B1):
        r["state"] = "PARTIAL"
    return r


def check_lock2():
    r = {"lock": "L2-B3-LEASE", "state": "FAIL", "detail": []}
    if not os.path.isdir(B3):
        r["detail"].append("b3 目录不存在")
        return r
    vs = find_verdicts(B3)
    r["detail"].append("verdict_files=%d" % len(vs))
    closed = False
    for p in vs:
        t = read(p)
        if ("已闭合" in t) or ("PASS" in t and "未闭合" not in t):
            closed = True
            r["detail"].append("closed_evidence=%s" % os.path.basename(p))
            break
    r["state"] = "PASS" if closed else "PARTIAL"
    return r


def check_lock3():
    r = {"lock": "L3-C-WRITE-SURFACE-CLEAN", "state": "UNDECIDABLE", "detail": []}
    missing = [p for p in C_WRITE if not os.path.isfile(p)]
    if missing:
        r["detail"].append("missing=%d" % len(missing))
        for p in missing:
            r["detail"].append("  MISS " + p.replace(ROOT + "\\", ""))
    for p in C_WRITE:
        if os.path.isfile(p):
            mt = datetime.fromtimestamp(os.path.getmtime(p))
            fresh = mt.isoformat() > GATE_OPEN
            r["detail"].append("%s mtime=%s after_gate=%s" % (
                os.path.basename(p), mt.isoformat(timespec="seconds"), fresh))
    r["state"] = "INFO"   # 需人工判读：after_gate=True 的需确认是否为面-B 越界
    return r


def main():
    tz = timezone(timedelta(hours=8))
    now = datetime.now(tz).isoformat(timespec="seconds")
    res = {
        "checked_at": now,
        "gate_open_ref": GATE_OPEN,
        "locks": [check_lock1(), check_lock2(), check_lock3()],
    }
    l1, l2 = res["locks"][0]["state"], res["locks"][1]["state"]
    res["verdict"] = "READY_TO_REMIND" if (l1 == "PASS" and l2 == "PASS") else "NOT_YET"
    res["note"] = "L3 为 INFO（需人工确认面-B 是否越界改过 C 写面）；本脚本只做机械判据，不替代人工裁决。"

    print("== C 面就绪检查 ==")
    print("verdict:", res["verdict"])
    for lk in res["locks"]:
        print("  [%s] %s" % (lk["state"], lk["lock"]))
        for d in lk["detail"]:
            print("      " + d)
    print("note:", res["note"])

    os.makedirs(os.path.join(OUT_DIR, "c_ready"), exist_ok=True)
    out = os.path.join(OUT_DIR, "c_ready", "c_ready_%s.json" % now.replace(":", "").replace("-", ""))
    with open(out, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print("evidence:", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
