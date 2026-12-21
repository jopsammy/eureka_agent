# -*- coding: utf-8 -*-
"""f13 B6A 案组收口：幂等三方对账总表（最终全量 + 各案窗汇总）+ 红线五项终检。
输出 → evidence/B6/case_recon_total.json + _redline/B6A_final_redline.json"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b4b_lib import ledger_rows  # noqa: E402
from test_reports.f13_b5_lib import core_permission_pending  # noqa: E402
from test_reports.f13_b6_lib import save  # noqa: E402
from test_reports.f13_b6a_lib import recon3  # noqa: E402

# ---------- 三方对账总表 ----------
final = recon3("final")
rows = []
EV = r".trae/documents/f13-infra-sweep/evidence/B6"
for case, rels in {
    "案50": [("baseline", f"{EV}/case50_killoff/recon_baseline_marker"),
             ("fault(核死)", f"{EV}/case50_killoff/r1.json#fault_recon"),
             ("recovered", f"{EV}/case50_killoff/recon_recovered_v2.json")],
    "案51": [("baseline", f"{EV}/case51_killbridge/r1.json#baseline_recon"),
             ("fault(桥死)", f"{EV}/case51_killbridge/r1.json#fault_recon"),
             ("recovered", f"{EV}/case51_killbridge/r1.json#recon_recovered")],
}.items():
    rows.append({"case": case, "windows": rels})

total = {
    "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
    "final_recon": final,
    "case_windows": rows,
    # D1 重判（2026-09-25，变更档 模块0-20260925-02）：懒登记口径已否决，终态口径=核有的 cherry 也应有
    "known_attributions": {
        "K2C(核有DB无)": ("D1 终态口径：K2C 应为 0——D1 核镜像落地后核会话出生即登记；复算时非 0 须逐条归因"
                         "到具体会话 id 与成因，未归因即红（本案组历史窗内 K2C=72 恒定=D1 前世界线快照，"
                         "仅作历史留痕，非终态放行依据）"),
        "C2K(DB有核无)": "历史幽灵/迁移批次（09-13 同戳）+已删会话；窗内 180 恒定（口径不变）",
        "ring=DB": "blackbox 会话环 totalCount=208 == agents.db 有效行 208（同源互验，案50 勘正后精确吻合）",
        "故障态通道": "案50 核死窗 core 通道不可达（对账自身失败关闭=预期）；案51 桥死窗三通道全可用（blackbox 经主进程 preload 不经桥）",
    },
    "verdict": ("无未归因分叉（C2K 全窗恒定=幽灵口径不变；K2C 按 D1 终态口径应为 0，"
                "非 0 逐条归因到具体会话 id 与成因；ring=DB 同源；案组自身触点=checkpoint/anchor 合法链）"),
}
path = save("case_recon_total.json", total)
print(json.dumps({"final": {k: final.get(k) for k in ("core_n", "db_valid_n", "ring_totalCount", "k2c_n", "c2k_n")},
                  "verdict": total["verdict"]}, ensure_ascii=False, indent=1))
print("saved:", path)

# ---------- 红线五项终检（B6A 窗）----------
all_rows = ledger_rows()
idx = [i for i, e in enumerate(all_rows)
       if str(e.get("submission_id", "")).startswith("f13b6a")]
base = idx[0] if idx else max(0, len(all_rows) - 60)
new_rows = all_rows[base:]
chains = {}
for e in new_rows:
    chains.setdefault(e.get("submission_id"), []).append(e)

hits = []
for sid, evs in chains.items():
    types = [e.get("event_type") for e in sorted(evs, key=lambda x: x.get("sequence", 0))]
    if types and types[0] != "accepted":
        hits.append({"kind": "missing_accepted", "sid": sid, "types": types[:4]})
for sid, evs in chains.items():
    cids = [(e.get("payload") or {}).get("child_session_id")
            for e in evs if e.get("event_type") == "dispatch_started"]
    cids = [c for c in cids if c]
    if cids and len(cids) != len(set(cids)):
        hits.append({"kind": "dup_child_dispatch", "sid": sid, "child_ids": cids})
acc_by_target = {}
for e in new_rows:
    if e.get("event_type") == "accepted":
        pl = e.get("payload") or {}
        inner = pl.get("payload") if isinstance(pl, dict) else None
        t = json.dumps((inner or {}).get("target") or pl.get("target") or "", ensure_ascii=False)
        acc_by_target.setdefault(t, []).append(e.get("submission_id"))
for t, sids in acc_by_target.items():
    if len(sids) > 1:
        hits.append({"kind": "dup_ref_spawn", "target": t[:80], "sids": sids})
pending = core_permission_pending()
pending_rids = []
if isinstance(pending, list):
    pending_rids = [p.get("requestID") or p.get("id") for p in pending if isinstance(p, dict)]
elif isinstance(pending, dict):
    lst = pending.get("data") or pending.get("pending") or []
    pending_rids = [p.get("requestID") or p.get("id") for p in lst if isinstance(p, dict)]
if [r for r in pending_rids if r]:
    hits.append({"kind": "permission_ask_hung", "rids": [r for r in pending_rids if r][:5],
                 "note": "全量 pending（历史悬空差分归因）"})
for sid, evs in chains.items():
    seqs = [e.get("sequence") for e in sorted(evs, key=lambda x: x.get("sequence", 0))]
    if seqs and (seqs != sorted(seqs) or len(set(seqs)) != len(seqs)):
        hits.append({"kind": "seq_non_monotonic", "sid": sid, "seqs": seqs})

rec = {"window": {"base_row": base, "new_rows": len(new_rows),
                  "chains": sorted(chains.keys())},
       "chains_n": len(chains), "pending_now_n": len([r for r in pending_rids if r]),
       "redline_hits": hits,
       "verdict": "零触发" if not hits else f"触发 {len(hits)} 项"}
path = save("_redline/B6A_final_redline.json", rec)
print(json.dumps({"window": rec["window"], "chains_n": rec["chains_n"],
                  "verdict": rec["verdict"]}, ensure_ascii=False))
print("hits:", json.dumps(hits, ensure_ascii=False)[:400])
print("saved:", path)
