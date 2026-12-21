# -*- coding: utf-8 -*-
"""f13 B6C 案组红线终检：五项红线差分 → evidence/B6/_redline/B6C_final_redline.json。
窗口口径：本案组（案45-49）f13b6-c45/c46/diag 前缀圈定 + 核 pending ask 全量 +
重启窗 ledger 漂移复核（案46 判据内已核：+3 事件=自身 anchor→rejected 链）。
"""
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b4b_lib import ledger_rows  # noqa: E402
from test_reports.f13_b5_lib import core_permission_pending  # noqa: E402
from test_reports.f13_b6_lib import save  # noqa: E402

all_rows = ledger_rows()
b6c_idx = [i for i, e in enumerate(all_rows)
           if str(e.get("submission_id", "")).startswith(("f13b6-c45", "f13b6-c46"))]
base = b6c_idx[0] if b6c_idx else max(0, len(all_rows) - 100)
new_rows = all_rows[base:]

rec = {"window": {"base_row": base, "new_rows": len(new_rows),
                  "b6c_chains": sorted({e.get("submission_id") for e in new_rows
                                        if str(e.get("submission_id", "")).startswith(("f13b6-c45", "f13b6-c46", "f13b6-c48"))})}}
chains = {}
for e in new_rows:
    chains.setdefault(e.get("submission_id"), []).append(e)
rec["chains_n"] = len(chains)
hits = []

# ① 缺 accepted 首段
for sid, evs in chains.items():
    types = [e.get("event_type") for e in sorted(evs, key=lambda x: x.get("sequence", 0))]
    if types and types[0] != "accepted":
        hits.append({"kind": "missing_accepted", "sid": sid, "types": types[:4]})

# ② 同 child 双行
for sid, evs in chains.items():
    cids = [(e.get("payload") or {}).get("child_session_id")
            for e in evs if e.get("event_type") == "dispatch_started"]
    cids = [c for c in cids if c]
    if cids and len(cids) != len(set(cids)):
        hits.append({"kind": "dup_child_dispatch", "sid": sid, "child_ids": cids})

# ③ 同 ref 双拉起（同 target 多 accepted）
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

# ④ permission ask 挂起
pending = core_permission_pending()
pending_rids = []
if isinstance(pending, list):
    pending_rids = [p.get("requestID") or p.get("id") for p in pending if isinstance(p, dict)]
elif isinstance(pending, dict):
    lst = pending.get("data") or pending.get("pending") or []
    pending_rids = [p.get("requestID") or p.get("id") for p in lst if isinstance(p, dict)]
rec["pending_now_n"] = len([r for r in pending_rids if r])
if [r for r in pending_rids if r]:
    hits.append({"kind": "permission_ask_hung", "rids": [r for r in pending_rids if r][:5],
                 "note": "全量 pending（含历史悬空项——差分归因）"})

# ⑤ seq 单调
for sid, evs in chains.items():
    seqs = [e.get("sequence") for e in sorted(evs, key=lambda x: x.get("sequence", 0))]
    if seqs and (seqs != sorted(seqs) or len(set(seqs)) != len(seqs)):
        hits.append({"kind": "seq_non_monotonic", "sid": sid, "seqs": seqs})

rec["redline_hits"] = hits
rec["verdict"] = "零触发" if not hits else f"触发 {len(hits)} 项"
path = save("_redline/B6C_final_redline.json", rec)
print(json.dumps({"window": rec["window"], "chains_n": rec["chains_n"],
                  "pending_now_n": rec["pending_now_n"], "verdict": rec["verdict"]}, ensure_ascii=False))
print("hits:", json.dumps(hits, ensure_ascii=False)[:500])
print("saved:", path)
