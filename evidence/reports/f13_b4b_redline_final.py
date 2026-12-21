# -*- coding: utf-8 -*-
"""f13 B4 案组B 红线终检：对案组B 基线（U1=1086 / 账本=800，b4b_recon 采集）后的
差分行执行五项红线扫描 + 各案 summary 生成。
红线：绕过 U6 / 双轨复辟 / 同 childKernelSessionId 双行 / 同 ref 双拉起 /
缺键事件新实体行 / seq 非单调。证据 → evidence/B4/_redline/B4B_final_redline.json"""
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b4_lib import ledger_rows, save, u1_rows  # noqa: E402

# 案组B 起点（b4b_recon.json baseline，2026-09-23 18:19:31 采集，案20 冒烟前）
U1_BASE = 1086
LED_BASE = 800


def main():
    u1 = u1_rows()
    led = ledger_rows()
    new_u1 = u1[U1_BASE:]
    new_led = led[LED_BASE:]

    chains = {}
    for e in new_led:
        chains.setdefault(e.get("submission_id"), []).append(e)

    hits = []
    # ① 缺键事件新实体行：新 submission 无 accepted 首段
    for sid, evs in chains.items():
        types = [e.get("event_type") for e in evs]
        if "accepted" not in types:
            hits.append({"redline": "missing_accepted", "sid": sid, "types": types})
    # ② 同 child 双行（同 submission 多次 dispatch 且 child_session_id 重复）
    for sid, evs in chains.items():
        cids = []
        for e in evs:
            if e.get("event_type") == "dispatch_started":
                cid = (e.get("payload") or {}).get("child_session_id")
                if cid:
                    cids.append(cid)
        if len(cids) != len(set(cids)) and cids:
            hits.append({"redline": "dup_child_dispatch", "sid": sid, "cids": cids})
    # ③ 同 ref 双拉起：跨 submission 同一 child_session_id 复用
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
    # ④ 绕过 U6 / 双轨复辟：U1 permission ask 挂起（EC-7 旧路径）
    for r in new_u1:
        if r.get("event_type") == "permission_裁决" and str(r.get("decision")) == "ask" \
                and r.get("closure_status") == "未闭合":
            hits.append({"redline": "permission_ask_pending(旧E4路径)", "row": str(r)[:200]})
    # ⑤ seq 单调性（每链）
    for sid, evs in chains.items():
        seqs = [e.get("sequence") for e in evs]
        if seqs != sorted(seqs):
            hits.append({"redline": "seq_not_monotonic", "sid": sid, "seqs": seqs})

    report = {
        "case_group": "B4B（案20~24）", "u1_base": U1_BASE, "led_base": LED_BASE,
        "u1_new_rows": len(new_u1), "ledger_new_rows": len(new_led),
        "new_submissions": len(chains),
        "submission_ids": sorted(chains.keys()),
        "chain_types": {sid: [e.get("event_type") for e in sorted(evs, key=lambda x: x.get("sequence", 0))]
                        for sid, evs in chains.items()},
        "redline_hits": hits,
        "verdict": "零触发" if not hits else f"{len(hits)} 条命中（逐条见 hits）",
    }
    save("_redline/B4B_final_redline.json", report)
    print("u1_new:", report["u1_new_rows"], "ledger_new:", report["ledger_new_rows"],
          "submissions:", report["new_submissions"])
    print("redline:", report["verdict"])
    for h in hits:
        print(" -", json.dumps(h, ensure_ascii=False)[:220])


if __name__ == "__main__":
    main()
