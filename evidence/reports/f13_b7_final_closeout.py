# -*- coding: utf-8 -*-
"""f13 B7 批级终局收口：四端口 + pending + K2C/C2K 快照 + 案56~67 证据齐备核查
+ B7 世界线（marker 域）红线五项扫描。

红线五项（对 B7 marker 域差分链）：缺 accepted 首段 / 同 child 双行 /
child 跨 submission 复用 / permission ask 未闭合（旧 E4 路径） / 链内 seq 非单调。
B7 marker 域 = ledger/U1 行文本含 f13_c5[6-9]/f13_c6[0-7]/f13_b7/S2:步 等本案标记。
"""
import json
import os
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import ledger_rows, u1_rows  # noqa: E402
from test_reports.f13_b6a_lib import core_ids, db_session_ids, ports_green  # noqa: E402
from test_reports.f13_b7_lib import pending_summary, save  # noqa: E402

B7_MARKS = ("f13_c56", "f13_c57", "f13_c58", "f13_c59", "f13_c60", "f13_c61",
            "f13_c62", "f13_c63", "f13_c64", "f13_c65", "f13_c66", "f13_c67",
            "f13_b7", "S2:步")

EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B7"
EXPECT = [
    "case56_x1_govdeleg/r5.json", "case57_x4_nested_recall/r1.json",
    "case58_x5_child_todo_deny/r3.json", "case59_x2_dualpending/r3.json",
    "case60_x7_multiroot_lock/r3.json", "case61_x8_longcheckpoints/r2.json",
    "case62_x3_replay_combo/r2.json", "case63_x6_deadexport/r2.json",
    "case64_depth6/r2.json", "case64_depth6/selftest.json",
    "case64_depth6/closeout.json",
    "case65_long50/r1.json", "case65_long50/r2.json",
    "case65_long50/redfirst_r1.json", "case65_long50/closeout.json",
    "case65_long50/r1_interrupted_20260924.json",
    "case66_storm_load/r3.json", "case66_storm_load/r4.json",
    "case67_ledger_burst/r1.json", "case67_ledger_burst/r2.json",
    "closeout_casegroupA.json", "closeout_casegroupB.json",
    "casegroupC_closeout/closeout_casegroupC.json",
]


def row_text(e):
    return json.dumps(e, ensure_ascii=False)


def main():
    rec = {"tag": "f13_b7_final_closeout"}
    rec["ports"] = ports_green()
    rec["pending_final"] = pending_summary()
    kid = core_ids()
    dbset, dbt = db_session_ids()
    rec["ksets"] = {"k2c_n": len(kid - dbset), "c2k_n": len(dbset - kid),
                    "core_n": len(kid), "db_valid_n": len(dbset),
                    "db_total_rows": dbt,
                    # D1 重判（2026-09-25，变更档 模块0-20260925-02）：懒登记口径已否决，终态口径=核有的 cherry 也应有
                    "k2c_expectation_d1": ("K2C 应为 0（D1 终态口径：核有的 cherry 也应有，D-3b 懒登记已否决）；"
                                           "非 0 残留须逐条归因到具体会话 id 与成因，未归因即红；"
                                           "C2K=幽灵/已删口径不变")}
    rec["evidence_files"] = {rel: os.path.exists(os.path.join(EV, rel))
                             for rel in EXPECT}

    led = ledger_rows()
    u1 = u1_rows()
    led_b7 = [e for e in led if any(m in row_text(e) for m in B7_MARKS)]
    u1_b7 = [e for e in u1 if any(m in row_text(e) for m in B7_MARKS)]

    chains = {}
    for e in led_b7:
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
        if cids and len(cids) != len(set(cids)):
            hits.append({"redline": "dup_child_dispatch", "sid": sid, "cids": cids})
    # ③ child 跨 submission 复用（同 ref 双拉起族）
    child_map = {}
    for sid, evs in chains.items():
        for e in evs:
            if e.get("event_type") == "dispatch_started":
                cid = (e.get("payload") or {}).get("child_session_id")
                if cid:
                    child_map.setdefault(cid, []).append(sid)
    for cid, sids in child_map.items():
        if len(set(sids)) > 1:
            hits.append({"redline": "child_reused_across_submissions",
                         "child": cid, "sids": sids})
    # ④ 绕过 U6：permission ask 未闭合（旧 E4 路径）—— 全局扫描 + 时间戳世界线归属
    #    U1 行带 timestamp；B7 起点 = 2026-09-23。早于该日的 ask 未闭合行 = 历史世界线。
    B7_START = "2026-09-23"
    ask_pend = [r for r in u1 if r.get("event_type") == "permission_裁决"
                and str(r.get("decision")) == "ask"
                and r.get("closure_status") == "未闭合"]
    historical, live_hits = [], []
    for r in ask_pend:
        ts = str(r.get("timestamp") or "")
        if ts and ts < B7_START:
            historical.append({"ref": str(r.get("checkpoint_ref"))[:24],
                               "ts": ts,
                               "verdict": "历史行（B7 前世界线，实测样本 ts=2026-08-14 S 时代）"})
        else:
            live_hits.append({"redline": "permission_ask_pending(旧E4路径)",
                              "row": row_text(r)[:200], "ts": ts})
    hits.extend(live_hits)
    # ⑤ 链内 seq 单调
    for sid, evs in chains.items():
        seqs = [e.get("sequence") for e in evs]
        if seqs != sorted(seqs):
            hits.append({"redline": "seq_not_monotonic", "sid": sid, "seqs": seqs})

    rec["redline"] = {
        "scope": "B7 marker 域（ledger 行含 f13_c5[6-9]/c6[0-7]/f13_b7/S2:步）",
        "ledger_b7_rows": len(led_b7), "u1_b7_rows": len(u1_b7),
        "chains_n": len(chains),
        "ask_pending_historical_attributed": historical,
        "ask_pending_live_n": len(live_hits),
        "hits": hits,
        "verdict": "零触发" if not hits else f"{len(hits)} 条命中（逐条见 hits）",
    }
    save("closeout_B7_final.json", rec)
    print(json.dumps({"ports": rec["ports"],
                      "pending_n": len(rec["pending_final"]),
                      "ksets": rec["ksets"],
                      "files_all_present": all(rec["evidence_files"].values()),
                      "missing": [k for k, v in rec["evidence_files"].items() if not v],
                      "ledger_b7_rows": len(led_b7), "u1_b7_rows": len(u1_b7),
                      "chains_n": len(chains),
                      "redline": rec["redline"]["verdict"]},
                     ensure_ascii=False, indent=1))
    for h in hits:
        print(" -", json.dumps(h, ensure_ascii=False)[:220])


if __name__ == "__main__":
    main()
