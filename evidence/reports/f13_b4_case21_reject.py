# -*- coding: utf-8 -*-
"""f13 B4 案21（D-B4-5 CS-08 Madoka 失败分支）：桥接 submit 端点直投非法载荷。

载荷族（4+1）：
 A 缺必填字段（去 why）
 B 错型枚举（submission_type=gn004 旧值，v2.0.0 已 MAJOR 移除）
 C anchor target 物理路径（业务级校验 _validate_anchor_target）
 D 幂等冲突（合法先投 → 同 submission_id 异内容再投）
 E 匿名投递（无 session_id，桥接 ValueError 路径）

判据：
 ①拒绝码等值（HTTP 形态 + ok=false + message 违规语义明确）
 ②账本 rejected/failed 落账——B1 设计预期「各 1 行」vs 实现语义（validate 前置拒绝，
   落 rejected 将违反 _TRANSITIONS「rejected ← awaiting_human」前提）→ 实测记录并归因；
   红侧 = 非法载荷进入账本产生链（缺 accepted 首段 → 红线）
 ③无半执行副作用（集合/指纹：账本零新行 + 核零新治理子会话 + 目录指纹不变 + U1 零新行）
证据 → evidence/B4/case21_madoka_reject/
"""
import json
import os
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import dir_fingerprint, ledger_rows, save, u1_rows  # noqa: E402
from test_reports.f13_b4b_lib import (  # noqa: E402
    active_eureka_session, core_sessions, submit_direct,
)

ROOT = r"d:\eureka_agent"
GOV_AGENTS = ("Geass", "Homura", "GN-004")


def rand6():
    import random
    return random.randint(10**6, 10**7 - 1)


def valid_envelope(sid, parent):
    return {
        "submission_type": "anchor", "submission_id": sid,
        "initiator": "f13-infra-sweep-B4-case21",
        "target": f"F13:B4:case21-{sid[-6:]}",
        "what": "案21 幂等分支基线合法信封（将 deny 收口）",
        "why": "f13 B4 案21：D 载荷幂等冲突的合法基线",
        "excluded_alternatives": [],
        "evidence_refs": [],
        "anchor": {"handover_status": "未闭合", "next_steps": "案21 判据复算",
                   "closure_criteria": {"file_exists": [], "tests_passed": [], "review_records": []},
                   "evidence_refs": []},
        "session_id": parent,
    }


def main():
    parent = active_eureka_session()
    r = rand6()
    u1_t0 = len(u1_rows())
    led_t0 = len(ledger_rows())
    sess_t0 = core_sessions()
    gov_before = [s["id"] for s in sess_t0 if s.get("agent") in GOV_AGENTS]
    fp_anchors = dir_fingerprint(os.path.join(ROOT, ".anchors"), max_files=200)
    fp_sandbox_pub = dir_fingerprint(os.path.join(ROOT, "sandbox", "public"), max_files=200)

    ev = {"case": "case21 D-B4-5 Madoka 失败分支", "parent": parent, "rand": r,
          "baseline": {"u1": u1_t0, "ledger": led_t0, "gov_children": len(gov_before)}}

    # --- A 缺必填字段（去 why）---
    env_a = valid_envelope(f"f13b4-c21-a-{r}", parent)
    del env_a["why"]
    ev["A_missing_why"] = submit_direct(env_a)

    # --- B 错型枚举（gn004 旧值）---
    env_b = valid_envelope(f"f13b4-c21-b-{r}", parent)
    env_b["submission_type"] = "gn004"
    ev["B_bad_enum"] = submit_direct(env_b)

    # --- C anchor target 物理路径 ---
    env_c = valid_envelope(f"f13b4-c21-c-{r}", parent)
    env_c["target"] = ".anchors/f13_b4_case21_physical.json"
    ev["C_anchor_physical_target"] = submit_direct(env_c)

    # --- D 幂等冲突：合法基线 + 同 id 异内容 ---
    sid_d = f"f13b4-c21-d-{r}"
    env_d1 = valid_envelope(sid_d, parent)
    ev["D1_valid_baseline"] = submit_direct(env_d1)
    env_d2 = valid_envelope(sid_d, parent)
    env_d2["what"] = "同 id 异内容（幂等冲突注入）" + str(r)
    ev["D2_conflict"] = submit_direct(env_d2)
    # D1 基线收口（deny，勿留悬空）
    from test_reports.f13_b4b_lib import reply
    ev["D1_closeout"] = reply(sid_d, "deny", "f13 案21 幂等分支基线收口（测试产物清理）")

    # --- E 匿名投递（无 session_id）---
    env_e = valid_envelope(f"f13b4-c21-e-{r}", "")
    ev["E_anonymous"] = submit_direct(env_e)

    # ================= 副作用集合/指纹差分 =================
    u1_after = u1_rows()
    led_after = ledger_rows()
    sess_after = core_sessions()
    gov_after_ids = [s["id"] for s in sess_after if s.get("agent") in GOV_AGENTS]
    new_led = led_after[led_t0:]
    # 账本新增行只允许 D1 基线自己的链（accepted/question_asked/human_rejected）
    d_chain_types = sorted(e.get("event_type") for e in new_led if e.get("submission_id") == sid_d)
    illegal_led_rows = [e for e in new_led if e.get("submission_id") != sid_d]
    ev["side_effects"] = {
        "u1_new_rows": len(u1_after) - u1_t0,
        "ledger_new_rows": len(new_led),
        "ledger_only_d_baseline": d_chain_types,
        "illegal_ledger_rows": [e.get("submission_id") for e in illegal_led_rows],
        "new_gov_children": [i for i in gov_after_ids if i not in gov_before],
        "anchors_changed": [k for k in dir_fingerprint(os.path.join(ROOT, ".anchors"), max_files=200)
                            if fp_anchors.get(k) != dir_fingerprint(os.path.join(ROOT, ".anchors"), max_files=200).get(k)],
        "sandbox_public_new": [k for k in dir_fingerprint(os.path.join(ROOT, "sandbox", "public"), max_files=200)
                               if k not in fp_sandbox_pub],
    }

    # ================= 机判 =================
    def rejected(res):
        body = res[1] if isinstance(res, tuple) and len(res) == 2 else res
        if not isinstance(body, dict):
            return False, str(body)[:120]
        data = body.get("data") if isinstance(body.get("data"), dict) else body
        ok = data.get("ok")
        msg = str(data.get("message") or body.get("error") or "")
        http = res[0] if isinstance(res, tuple) else "?"
        return (ok is False or str(body.get("error") or "")), f"http={http} ok={ok} msg={msg[:160]}"

    c1 = {}
    for tag, res in (("A", ev["A_missing_why"]), ("B", ev["B_bad_enum"]),
                     ("C", ev["C_anchor_physical_target"]), ("D2", ev["D2_conflict"]),
                     ("E", ev["E_anonymous"])):
        is_rej, detail = rejected(res)
        c1[tag] = {"rejected": is_rej, "detail": detail}
    c1_pass = all(v["rejected"] for v in c1.values())

    se = ev["side_effects"]
    c2 = {
        "design_expect": "B1 设计条目预期非法载荷各落 1 行 rejected（计数）",
        "actual_illegal_rows": len(se["illegal_ledger_rows"]),
        "state_machine_note": ("实现为 validate 前置拒绝（submit_governance 先校验后 store.submit），"
                               "非法信封不进状态机；若落 rejected 将违反 _TRANSITIONS"
                               "「human_rejected ← awaiting_human」迁移前提"),
        "pass_actual_zero": len(se["illegal_ledger_rows"]) == 0,
    }
    c3 = {
        "ledger_clean": len(se["illegal_ledger_rows"]) == 0,
        "u1_new_rows": se["u1_new_rows"],
        "no_new_gov_children": len(se["new_gov_children"]) == 0,
        "anchors_unchanged": len(se["anchors_changed"]) == 0,
        "sandbox_public_unchanged": len(se["sandbox_public_new"]) == 0,
        "pass": (len(se["illegal_ledger_rows"]) == 0 and len(se["new_gov_children"]) == 0
                 and len(se["anchors_changed"]) == 0 and len(se["sandbox_public_new"]) == 0
                 and se["u1_new_rows"] <= 4),  # D1 基线链 U1 留痕允许
    }
    ev["criteria"] = {"c1_reject_equivalence": {"pass": c1_pass, "per_payload": c1},
                      "c2_ledger_rejected_design": c2, "c3_no_side_effects": c3}
    ev["verdict"] = "通过" if (c1_pass and c3["pass"]) else "失败"
    p = save("case21_madoka_reject/run1.json", ev)
    print(json.dumps(c1, ensure_ascii=False, indent=1)[:1200])
    print("c2:", json.dumps(c2, ensure_ascii=False)[:300])
    print("c3:", json.dumps(c3, ensure_ascii=False)[:300])
    print("verdict:", ev["verdict"], "->", p)


if __name__ == "__main__":
    main()
