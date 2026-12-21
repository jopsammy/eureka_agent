# -*- coding: utf-8 -*-
"""f13 B5 红线终检：对案组基线（U1=1175 / 账本=866，2026-09-23 21:0x 核重启后采集）后的
差分行执行五项红线扫描（B4 器械改参）+ f8 R6 引证汇总。
红线：绕过 U6 / 双轨复辟 / 同 child 双行 / 同 ref 双拉起 / 缺键事件新实体行 / seq 非单调。
证据 → evidence/B5/_redline/B5A_final_redline.json"""
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b4_lib import ledger_rows, u1_rows  # noqa: E402
from test_reports.f13_b5_lib import U1_BASE, LED_BASE, save  # noqa: E402


def main():
    u1 = u1_rows()
    led = ledger_rows()
    new_u1 = u1[U1_BASE:]
    new_led = led[LED_BASE:]

    chains = {}
    for e in new_led:
        chains.setdefault(e.get("submission_id"), []).append(e)

    hits = []
    # ① 缺键事件新实体行
    for sid, evs in chains.items():
        types = [e.get("event_type") for e in evs]
        if "accepted" not in types:
            hits.append({"redline": "missing_accepted", "sid": sid, "types": types})
    # ② 同 child 双行
    for sid, evs in chains.items():
        cids = []
        for e in evs:
            if e.get("event_type") == "dispatch_started":
                cid = (e.get("payload") or {}).get("child_session_id")
                if cid:
                    cids.append(cid)
        if len(cids) != len(set(cids)) and cids:
            hits.append({"redline": "dup_child_dispatch", "sid": sid, "cids": cids})
    # ③ 同 ref 双拉起（child 跨 submission 复用）
    child_map = {}
    for sid, evs in chains.items():
        for e in evs:
            if e.get("event_type") == "dispatch_started":
                cid = (e.get("payload") or {}).get("child_session_id")
                if cid:
                    child_map.setdefault(cid, []).append(sid)
    for cid, sids in child_map.items():
        if len(set(sids)) > 1:
            hits.append({"redline": "child_reused_across_submissions", "child": cid, "sids": sids})
    # ④ 绕过 U6 / 双轨复辟（U1 permission ask 挂起未闭合）
    for r in new_u1:
        if r.get("event_type") == "permission_裁决" and str(r.get("decision")) == "ask" \
                and r.get("closure_status") == "未闭合":
            hits.append({"redline": "permission_ask_pending(旧E4路径)", "row": str(r)[:200]})
    # ⑤ seq 单调性
    for sid, evs in chains.items():
        seqs = [e.get("sequence") for e in evs]
        if seqs != sorted(seqs):
            hits.append({"redline": "seq_not_monotonic", "sid": sid, "seqs": seqs})

    report = {
        "case_group": "B5A（H5 启用 + 案25~28）", "u1_base": U1_BASE, "led_base": LED_BASE,
        "u1_new_rows": len(new_u1), "ledger_new_rows": len(new_led),
        "new_submissions": len(chains),
        "submission_ids": sorted(chains.keys()),
        "chain_types": {sid: [e.get("event_type") for e in sorted(evs, key=lambda x: x.get("sequence", 0))]
                        for sid, evs in chains.items()},
        "redline_hits": hits,
        "f8_R6": {
            "判据原文": "R6 假数据替代内核真值 | s2-b 红线 4：子会话内容须由核真实数据驱动 | "
                      "DevTools 有 GET /api/session/<childSessionId>/message 且响应含工具调用记录",
            "核侧（GET 响应含工具记录）": "绿——案27 r1/r2 child message 均含 read 工具 part"
                                      "（case27_f8_recheck/r1.json:r6_core_truth.core_child_tools=['read']；r2 同）",
            "UI 消费侧": "不可达——委派呈现链缺席（案26/27），无子会话只读详情入口可核 UI 数据源；"
                     "无可观测的『假数据』实体（呈现整体缺席而非替代）",
            "R6 结论": "零触发（无假数据替代证据；呈现缺席另归 F5/渲染断链）",
        },
        "verdict": "零触发" if not hits else f"{len(hits)} 条命中（逐条见 hits）",
    }
    save("_redline/B5A_final_redline.json", report)
    print("u1_new:", report["u1_new_rows"], "ledger_new:", report["ledger_new_rows"],
          "submissions:", report["new_submissions"])
    print("redline:", report["verdict"])
    for h in hits:
        print(" -", json.dumps(h, ensure_ascii=False)[:220])


if __name__ == "__main__":
    main()
