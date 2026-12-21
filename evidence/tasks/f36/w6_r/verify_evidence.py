# -*- coding: utf-8 -*-
"""f36 W6-R · 证据独立复算（只读；不信任各脚本的 value 字段，从原始 detail 重算）。

C-01 / SB-B 补正（2026-11-09）：
- 首跑（f40/verify，08:51:15）曾判 MISMATCH：`R2 measured but no successful restore evidence`。
- 原因：R2 是 R6 同一窗口 fallback 态的**派生观测**（R6.r2_ref 指向 R2），本身不执行 restore，
  其复原由 R6 的 finally 承担（R6.restore.restored=true）。原判据对派生轮错误地强制要求自带 restore —— D-T1 oracle 缺陷。
- 已修正为：R2 不单独要求 restore，但**必须与 R6 fallback 同 leaseId/pid/actualPort**（否则视为错配）。
- 本次补 `--red-first-proof`：对修正后的判据做两跑制红先证（RED=反事实断言必抛 AssertionError；GREEN=正向断言通过）。
"""
from __future__ import annotations

import copy
import json
import os
import time

import w6r_common as c

FILES = {
    "R0": "R0_baseline.json",
    "R1": "R1_canonical.json",
    "R2": "R2_fallback_consumer.json",
    "R3": "R3_fallback4098.json",
    "R4": "R4_stale_reclaim.json",
    "R5": "R5_ours_unhealthy.json",
    "R5b": "R5b_ours_unhealthy_startup.json",
    "R6": "R6_adopt_fallback.json",
    "R7": "R7_second_guard_kernel.json",
    "R8": "R8_restore.json",
}

# 自身执行 finally 复原的轮次；R2 为 R6 派生观测，不在此列（由 R6 覆盖，见 R2↔R6 同态校验）。
RESTORE_REQUIRED = ("R3", "R4", "R5", "R5b", "R6", "R7")


def load_all():
    data = {}
    missing = []
    for rid, fn in FILES.items():
        doc = c.read_json(os.path.join(c.OUT_DIR, fn))
        data[rid] = doc
        if not doc:
            missing.append(fn)
    return data, missing


def evaluate(data):
    """纯判据：输入各轮原始 JSON，输出 mismatches/rounds/missing（不写盘、不读时钟）。"""
    out = {"rounds": {}, "mismatches": [], "missing": []}
    for rid, fn in FILES.items():
        doc = data.get(rid)
        if not doc:
            out["missing"].append(fn)
            continue
        out["rounds"][rid] = {
            "value": doc.get("value"),
            "red_all": doc.get("red_all"),
            "checks_all": all((doc.get("checks") or {}).values()) if doc.get("checks") else None,
            "selfcheck_all": all((doc.get("selfcheck") or {}).values()) if doc.get("selfcheck") else None,
            "wall_s": doc.get("wall_s"),
            "recovery_errors": doc.get("recovery_errors") or [],
        }
        if doc.get("value") == "PASS":
            if not doc.get("red_all"):
                out["mismatches"].append("%s PASS but red_all=false" % rid)
            if doc.get("checks") and not all(doc["checks"].values()):
                out["mismatches"].append("%s PASS but checks not all true" % rid)
            if doc.get("selfcheck") and not all(doc["selfcheck"].values()):
                out["mismatches"].append("%s PASS but selfcheck not all true" % rid)
        # 仅对「自身执行 finally 复原」的轮次要求 restore 证据。
        if rid in RESTORE_REQUIRED and doc.get("value") in ("PASS", "FAIL"):
            rest = doc.get("restore") or {}
            if not (rest.get("restored") or (rest.get("after") or {}).get("ok")):
                out["mismatches"].append("%s measured but no successful restore evidence" % rid)

    # R2 ↔ R6 同态：R2 的复原由 R6 覆盖，替代「R2 自带 restore」的旧误判。
    d2 = data.get("R2") or {}
    l2 = ((d2.get("detail") or {}).get("state") or {}).get("lease") or {}
    d6 = data.get("R6") or {}
    l6f = ((d6.get("detail") or {}).get("fallback") or {}).get("lease") or {}
    if l2 and l6f:
        if l2.get("leaseId") != l6f.get("leaseId"):
            out["mismatches"].append("R2/R6 leaseId mismatch (R2 restore not covered by R6)")
        if l2.get("pid") != l6f.get("pid"):
            out["mismatches"].append("R2/R6 pid mismatch (R2 restore not covered by R6)")
        if l2.get("actualPort") != l6f.get("actualPort"):
            out["mismatches"].append("R2/R6 actualPort mismatch (R2 restore not covered by R6)")

    # ---- 从原始 detail 重算关键事实 ----
    d0 = data.get("R0") or {}
    snap0 = (d0.get("detail") or {}).get("snapshot") or {}
    lease0 = snap0.get("lease") or {}
    owners0 = snap0.get("owners") or {}
    if lease0.get("actualPort") != 4096:
        out["mismatches"].append("R0 raw lease.actualPort != 4096")
    if owners0.get("4096") != [lease0.get("pid")]:
        out["mismatches"].append("R0 raw owners(4096) != [lease.pid]")

    d1 = data.get("R1") or {}
    snap1 = (d1.get("detail") or {}).get("snapshot") or {}
    if ((snap1.get("lease") or {}).get("actualPort") != 4096):
        out["mismatches"].append("R1 raw lease.actualPort != 4096")

    d2 = data.get("R2") or {}
    st2 = (d2.get("detail") or {}).get("state") or {}
    if ((st2.get("lease") or {}).get("actualPort") != 4097):
        out["mismatches"].append("R2 raw lease.actualPort != 4097")

    d3 = data.get("R3") or {}
    fb3 = ((d3.get("detail") or {}).get("fallback") or {})
    if ((fb3.get("lease") or {}).get("actualPort") != 4098):
        out["mismatches"].append("R3 raw lease.actualPort != 4098")

    d4 = data.get("R4") or {}
    b4 = ((d4.get("detail") or {}).get("before") or {}).get("lease") or {}
    a4 = ((d4.get("detail") or {}).get("after") or {}).get("lease") or {}
    if a4.get("pid") == b4.get("pid"):
        out["mismatches"].append("R4 raw new pid == old pid")
    if a4.get("leaseId") == b4.get("leaseId"):
        out["mismatches"].append("R4 raw leaseId unchanged")

    d5 = data.get("R5") or {}
    conf = (d5.get("detail") or {}).get("confirms") or []
    if len(conf) >= 3:
        counts = [x.get("confirmCount") for x in conf[:3]]
        if counts != [1, 2, 3]:
            out["mismatches"].append("R5 raw first three confirmCount != [1,2,3]: %r" % (counts,))
    b5 = ((d5.get("detail") or {}).get("before") or {}).get("lease") or {}
    a5 = ((d5.get("detail") or {}).get("after") or {}).get("lease") or {}
    if a5.get("pid") == b5.get("pid"):
        out["mismatches"].append("R5 raw new pid == old pid")

    d5b = data.get("R5b") or {}
    conf5b = (d5b.get("detail") or {}).get("confirms") or []
    if len(conf5b) >= 3:
        counts5b = [x.get("confirmCount") for x in conf5b[:3]]
        if counts5b != [1, 2, 3]:
            out["mismatches"].append("R5b raw first three confirmCount != [1,2,3]: %r" % (counts5b,))
    else:
        out["mismatches"].append("R5b raw confirms < 3")
    b5b = ((d5b.get("detail") or {}).get("before") or {}).get("lease") or {}
    a5b = ((d5b.get("detail") or {}).get("after") or {}).get("lease") or {}
    if a5b.get("pid") == b5b.get("pid"):
        out["mismatches"].append("R5b raw new pid == old pid")

    d6 = data.get("R6") or {}
    fb6 = ((d6.get("detail") or {}).get("fallback") or {}).get("lease") or {}
    ad6 = ((d6.get("detail") or {}).get("adopted") or {}).get("lease") or {}
    g2 = ((d6.get("detail") or {}).get("fallback") or {}).get("guard") or {}
    g3 = ((d6.get("detail") or {}).get("adopted") or {}).get("guard") or {}
    if fb6.get("actualPort") != 4097:
        out["mismatches"].append("R6 raw fallback actualPort != 4097")
    if ad6.get("adopted") is not True:
        out["mismatches"].append("R6 raw adopted != true")
    if ad6.get("pid") != fb6.get("pid"):
        out["mismatches"].append("R6 raw adopted pid != pre-kill kernel pid")
    if g3.get("pid") == g2.get("pid"):
        out["mismatches"].append("R6 raw guard pid unchanged after restart")

    d7 = data.get("R7") or {}
    anomaly = ((d7.get("detail") or {}).get("anomaly") or {}).get("events") or []
    if d7.get("value") == "PASS" and not anomaly:
        out["mismatches"].append("R7 PASS but raw anomaly events empty")
    trip = ((d7.get("detail") or {}).get("second_guard") or {})
    if d7.get("value") == "PASS" and trip.get("rc") in (0, None):
        out["mismatches"].append("R7 PASS but second guard rc=%r" % (trip.get("rc"),))

    d8 = data.get("R8") or {}
    snap8 = (d8.get("detail") or {}).get("snapshot") or {}
    lease8 = snap8.get("lease") or {}
    owners8 = snap8.get("owners") or {}
    if lease8.get("actualPort") != 4096:
        out["mismatches"].append("R8 raw lease.actualPort != 4096")
    if owners8.get("4096") != [lease8.get("pid")]:
        out["mismatches"].append("R8 raw owners(4096) != [lease.pid]")
    base = data.get("R0") or {}
    base_owners = ((base.get("detail") or {}).get("snapshot") or {}).get("owners") or {}
    if owners8.get("8770") != base_owners.get("8770"):
        out["mismatches"].append("R8 raw owners(8770) != R0 baseline")
    if owners8.get("23333") != base_owners.get("23333"):
        out["mismatches"].append("R8 raw owners(23333) != R0 baseline")
    return out


def run_normal() -> int:
    t0 = time.monotonic()
    data, missing = load_all()
    out = evaluate(data)
    out["started_at"] = c.now_iso()
    out["missing"] = missing
    out["finished_at"] = c.now_iso()
    out["wall_s"] = round(time.monotonic() - t0, 3)
    out["verdict"] = "CONSISTENT" if not out["mismatches"] and not out["missing"] else "MISMATCH"
    c.write_json(os.path.join(c.OUT_DIR, "verify_evidence.json"), out)
    print(json.dumps(out, ensure_ascii=False)[:6000])
    return 0 if out["verdict"] == "CONSISTENT" else 1


def _try_red(fn):
    """RED 侧：对变质数据执行「断言无 mismatch」— 预期抛 AssertionError，返回是否按预期触发。"""
    corrupted = fn()
    r = evaluate(corrupted)
    raised = False
    try:
        assert not r["mismatches"], "counterfactual expected mismatches: %r" % (r["mismatches"],)
    except AssertionError:
        raised = True
    return r["mismatches"], raised


def run_red_first() -> int:
    t0 = time.monotonic()
    data, missing = load_all()
    steps = []
    ok = True

    # GREEN：真实数据正向断言通过
    g = evaluate(data)
    green_ok = (not g["mismatches"] and not g["missing"])
    steps.append({"step": "GREEN real data", "expect": "no mismatch", "mismatches": g["mismatches"], "ok": green_ok})
    ok = ok and green_ok

    # RED-1：破坏一个「要求 restore」的轮次（R6）的复原证据 → 断言必红（AssertionError）+ 命中 R6
    def corrupt_r6():
        d = copy.deepcopy(data)
        d["R6"]["restore"] = {"restored": False, "after": {"ok": False}}
        return d

    m6, raised6 = _try_red(corrupt_r6)
    hit6 = any(m.startswith("R6 measured but no successful restore evidence") for m in m6)
    ok = ok and raised6 and hit6
    steps.append({"step": "RED-1 break R6 restore", "expect": "AssertionError", "raised": raised6,
                  "intended_hit": hit6, "mismatches": m6, "ok": raised6 and hit6})

    # RED-2：破坏 R2↔R6 同态（leaseId 分叉）→ 证明「R2 不入 restore 强制」不是整体失明
    def corrupt_r2_link():
        d = copy.deepcopy(data)
        d["R2"]["detail"]["state"]["lease"]["leaseId"] = "DIVERGED-FOR-RED-FIRST-PROOF"
        return d

    m2, raised2 = _try_red(corrupt_r2_link)
    hit2 = any("R2/R6 leaseId mismatch" in m for m in m2)
    ok = ok and raised2 and hit2
    steps.append({"step": "RED-2 break R2/R6 lease link", "expect": "AssertionError", "raised": raised2,
                  "intended_hit": hit2, "mismatches": m2, "ok": raised2 and hit2})

    # GREEN-2：复原影响外的真实数据仍 CONSISTENT（确认 RED 变异未污染真实文件）
    g2 = evaluate(load_all()[0])
    green2_ok = not g2["mismatches"]
    ok = ok and green2_ok
    steps.append({"step": "GREEN re-check real data", "expect": "no mismatch", "mismatches": g2["mismatches"],
                  "ok": green2_ok})

    out = {
        "mode": "red-first-proof",
        "started_at": c.now_iso(),
        "finished_at": c.now_iso(),
        "wall_s": round(time.monotonic() - t0, 3),
        "ok": ok,
        "steps": steps,
    }
    c.write_json(os.path.join(c.OUT_DIR, "verify_redfirst.json"), out)
    print(json.dumps(out, ensure_ascii=False)[:6000])
    return 0 if ok else 1


def main() -> int:
    import sys
    if "--red-first-proof" in sys.argv:
        return run_red_first()
    return run_normal()


if __name__ == "__main__":
    raise SystemExit(main())
