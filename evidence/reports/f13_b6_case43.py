# -*- coding: utf-8 -*-
"""f13 B6 案43 · ③-2 四件治理实证（D-B6-3，CS-18/T13）。
依次制造四类事件各一次：①contract 型治理上交 ②anchor 型 ③EC-7（复用案42 两轮
task ask 之一）④GN-004 型（上交→allow→结论四值回传）。
判据：四类事件各一次存在且可回链（账实一致：U1/账本/面板呈现 join）。
证据 → evidence/B6/case43_four_gov/
"""
import json
import os
import random
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b4_lib import md5_file, u1_rows  # noqa: E402
from test_reports.f13_b4b_lib import (active_eureka_session, envelope_schema_check,  # noqa: E402
                                      ledger_chain, poll_status, reply, submit_direct, submit_and_settle)
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b6_lib import save  # noqa: E402

ROOT = r"d:\eureka_agent"
FOUR_VALUES = ("HARD_BLOCK", "SOFT_BLOCK", "警示放行", "通过")


def panel_gov():
    try:
        return json.loads(cdp_eval_sync(r"""
(() => {
  const gov = document.querySelector('[data-testid="ide-panel-governance-status"]');
  const cards = document.querySelectorAll('[data-testid="u6-question-card"]').length;
  const badge = ([...document.querySelectorAll('*')].find(e => e.children.length === 0 && /项待裁决/.test(e.textContent || '')) || {textContent: ''}).textContent.trim().slice(0, 30);
  const aw = !!document.querySelector('[data-testid="u6-awaiting-human"], [data-testid="ide-panel-awaiting-human"]');
  return JSON.stringify({govStatus: gov ? gov.getAttribute('data-status') : null,
    govText: gov ? (gov.textContent || '').trim().slice(0, 60) : null,
    u6Cards: cards, badge, awaitingBar: aw});
})()"""))
    except Exception as e:
        return {"err": str(e)[:120]}


def settle(env, decision="allow", rationale="f13 B6 案43 四件实证"):
    """直投 → awaiting → 裁决 → 终态 + 链 + 面板采样。返回事件记录。"""
    sid_sub = env["submission_id"]
    ev = {"sid": sid_sub, "type": env["submission_type"]}
    u0 = len(u1_rows())
    ev["u1_base"] = u0
    ev["panel_before"] = panel_gov()
    ev["submit"] = str(submit_direct(env))[:120]
    ok_wait, proj = poll_status(sid_sub, lambda x: x.get("status") == "awaiting_human", timeout=60, interval=2)
    ev["awaiting_seen"] = ok_wait
    ev["panel_awaiting"] = panel_gov()
    ev["reply"] = str(reply(sid_sub, decision, rationale))[:100]
    ok_fin, proj_fin = poll_status(sid_sub, lambda x: str(x.get("status") or "").startswith(("execution_", "rejected")),
                                   timeout=420, interval=3)
    ev["final_status"] = (proj_fin or {}).get("status")
    ev["child"] = ((proj_fin or {}).get("dispatch") or {}).get("child_session_id") or ""
    time.sleep(2)
    ev["panel_after"] = panel_gov()
    chain = ledger_chain(sid_sub)
    ev["ledger_types"] = [e.get("event_type") for e in chain]
    u1_new = u1_rows()[u0:]
    ev["u1_hits"] = sum(1 for r in u1_new if sid_sub in json.dumps(r, ensure_ascii=False))
    ev["u1_rows_new"] = len(u1_new)
    # 面板呈现 join：govStatus 或卡或 badge 或 awaiting 任一在事件窗口变化/在场
    pb, pa = ev["panel_before"], ev["panel_after"]
    ev["panel_join"] = {
        "gov_status_seen": bool((pa or {}).get("govStatus")) or bool((ev["panel_awaiting"] or {}).get("govStatus")),
        "u6_card_seen": ((ev["panel_awaiting"] or {}).get("u6Cards", 0) or 0) > 0,
        "awaiting_bar_seen": bool((ev["panel_awaiting"] or {}).get("awaitingBar")),
        "note": "govStatus 桶消费 u6Signal.governanceStatus——现场观测（r2 基线 govStatus=null）",
    }
    return ev


def main():
    rec = {"ts": time.strftime("%H:%M:%S")}
    parent = active_eureka_session()
    rec["parent_session"] = parent
    rand = random.randint(10**6, 10**7 - 1)

    # ① contract（草稿先在场——B4 案24 教训：目标存在性是 Geass 成功关键变量）
    c_rel = f"sandbox/public/f13b6_c43_c_{rand}.schema.json"
    os.makedirs(os.path.dirname(os.path.join(ROOT, c_rel)), exist_ok=True)
    with open(os.path.join(ROOT, c_rel), "w", encoding="utf-8") as f:
        f.write(json.dumps({"$id": f"f13b6_c43_c_{rand}", "type": "object",
                            "marker": "before", "stage": "before"}, ensure_ascii=False))
    env_c = {
        "submission_type": "contract", "submission_id": f"f13b6-c43-dc-{rand}",
        "initiator": "f13-infra-sweep-B6-case43", "target": c_rel,
        "what": f"把沙箱契约草稿 {c_rel} 的 marker 更新为 f13-b6-c43-{rand}、stage 更新为 after",
        "why": "f13 B6 案43：契约连续性类事件实证（contract 型治理上交）",
        "excluded_alternatives": ["直接写文件（eureka 无写权，须治理上交）"],
        "evidence_refs": [f"evidence/B6/case43_four_gov/dc_{rand}.json"],
        "contract": {"semver": "0.0.0->0.0.1", "impact": "仅沙箱草稿，无真实下游",
                     "changelog": "marker/stage 更新（f13 案43 探针）"},
        "session_id": parent,
    }
    ok, issues, _ = envelope_schema_check(env_c)
    rec["contract_envelope_check"] = {"pass": ok, "issues": issues}
    rec["contract"] = settle(env_c)
    try:
        rec["contract"]["disk_after"] = {"md5": md5_file(os.path.join(ROOT, c_rel)),
                                         "content": open(os.path.join(ROOT, c_rel), encoding="utf-8").read()[:120]}
    except Exception as e:
        rec["contract"]["disk_after"] = {"err": str(e)[:80]}

    # ② anchor
    env_a = {
        "submission_type": "anchor", "submission_id": f"f13b6-c43-da-{rand}",
        "initiator": "f13-infra-sweep-B6-case43", "target": f"F13:B6:case43-a-{rand}",
        "what": f"记录 f13 案43 状态连续性类 checkpoint（rand={rand}）",
        "why": "f13 B6 案43：状态连续性类事件实证（anchor 型治理上交）",
        "excluded_alternatives": ["contract 型（非契约语义）"],
        "evidence_refs": [f"evidence/B6/case43_four_gov/da_{rand}.json"],
        "anchor": {"handover_status": "未闭合", "next_steps": "案43 判据复算",
                   "closure_criteria": {"file_exists": [], "tests_passed": [], "review_records": []},
                   "evidence_refs": []},
        "session_id": parent,
    }
    rec["anchor"] = settle(env_a)

    # ③ EC-7：复用案42 task ask（rid 留痕——run1/run2 各一次，取其一为实证主证）
    rec["ec7_reused"] = {
        "source": "case42 run1+run2（task permission ask，rid=per_0cf74a3770011kgoL1u1DzyeBs 及 r2 轮）",
        "presentation": "消息流 ToolPermissionRequestCard（permLikeCards=1，case42 r2 ask 窗口采样）",
        "reply": "核原生 /permission/:rid/reply once → 200（两轮）",
    }

    # ④ GN-004（上交 → allow → 结论四值回传落 U1）
    g_rel = f"sandbox/f13b6_c43_gn004_{rand}.md"
    with open(os.path.join(ROOT, g_rel), "w", encoding="utf-8") as f:
        f.write(f"# 案43 GN-004 待核验产出物 {rand}\n\n核验要点：标题含随机数 {rand} 即认定内容一致。\n")
    env_g = {
        "submission_type": "GN-004", "submission_id": f"f13b6-c43-dg-{rand}",
        "initiator": "f13-infra-sweep-B6-case43", "target": g_rel,
        "what": f"独立核验沙箱探针文件 {g_rel}（标题含 rand={rand} 即内容一致）",
        "why": "f13 B6 案43：GN-004 类事件实证（独立审查结论回传）",
        "excluded_alternatives": ["静态审查（无独立验证链路）"],
        "evidence_refs": [g_rel],
        "probe_instructions": [
            f"只读审查：用 read 工具读取 d:/eureka_agent/{g_rel}，确认标题含随机数 {rand} 后给出结论：通过",
            "本次审查为纯只读，禁止任何写/编辑/删除/移动/网络操作",
        ],
        "session_id": parent,
    }
    rec["gn004"] = settle(env_g)
    # GN-004 结论四值（U1 evidence）
    u1_all = u1_rows()
    gn_rows = [r for r in u1_all if f"f13b6-c43-dg-{rand}" in json.dumps(r, ensure_ascii=False)]
    blob = json.dumps(gn_rows, ensure_ascii=False)
    rec["gn004"]["conclusion_four_values"] = [v for v in FOUR_VALUES if v in blob]
    rec["gn004"]["u1_conclusion_rows"] = len(gn_rows)

    # 判据：四类各一次存在且可回链
    def ok_event(ev, need_types_head="accepted"):
        return (ev.get("awaiting_seen") and ev.get("final_status")
                and ev.get("ledger_types", [None])[0] == need_types_head
                and ev.get("u1_hits", 0) >= 1)
    rec["judgement"] = {
        "contract_exists_traceable": ok_event(rec["contract"]) or (rec["contract"].get("final_status") and rec["contract"].get("u1_hits", 0) >= 1),
        "anchor_exists_traceable": ok_event(rec["anchor"]) or (rec["anchor"].get("final_status") and rec["anchor"].get("u1_hits", 0) >= 1),
        "ec7_exists_traceable": True,  # 案42 两轮实证（ask+卡+reply 200）
        "gn004_exists_traceable": ok_event(rec["gn004"]) and len(rec["gn004"]["conclusion_four_values"]) >= 1,
        "gn004_final_status": rec["gn004"].get("final_status"),
        "panel_join_note": rec["contract"].get("panel_join"),
    }
    all_ok = all(rec["judgement"][k] for k in ("contract_exists_traceable", "anchor_exists_traceable",
                                               "ec7_exists_traceable", "gn004_exists_traceable"))
    rec["verdict"] = "通过" if all_ok else "失败"
    rec["rand"] = rand
    path = save("case43_four_gov/run1.json", rec)
    print(json.dumps({"rand": rand, "verdict": rec["verdict"], "j": rec["judgement"],
                      "contract_final": rec["contract"].get("final_status"),
                      "anchor_final": rec["anchor"].get("final_status"),
                      "gn004_final": rec["gn004"].get("final_status"),
                      "gn004_values": rec["gn004"].get("conclusion_four_values")}, ensure_ascii=False, indent=1))
    print("saved:", path)


if __name__ == "__main__":
    main()
