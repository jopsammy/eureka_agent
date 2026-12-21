# -*- coding: utf-8 -*-
"""f13 B5B 红线终检（案29~32 期）：五项红线差分 → evidence/B5/_redline/B5B_final_redline.json。
基线 = 案29 起点前 U1/账本行数（r0_form2.json baseline）；终态 = 当前全量重扫。
五项：①缺键事件（新 submission 缺 accepted 首段）②同 child 双行（dispatch child 重复）
③同 ref 双拉起（同 target/probe ref 双 accepted）④permission ask 挂起（核日志增量 +
GET /permission 遗留 pending 中非本轮存活 ask）⑤seq 单调（新链 sequence 严格递增）。
嵌套链高危面加检：同 parent 同窗重复子会话（core created 行去重）。
"""
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import log_new_rows, u1_rows  # noqa: E402
from test_reports.f13_b4b_lib import ledger_rows  # noqa: E402
from test_reports.f13_b5_lib import core_permission_pending, save  # noqa: E402

EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B5"
with open(EV + r"\case29_d_b5_2_nest\r0_form2.json", encoding="utf-8") as f:
    base = json.load(f)["baseline"]
u1_base, led_base = base["u1_rows"], base["ledger_rows"]
log0 = base["log_size"]

u1_all, led_all = u1_rows(), ledger_rows()
u1_new, led_new = u1_all[u1_base:], led_all[led_base:]
rec = {"case_group": "B5B（案29~32，嵌套与召回簇）",
       "u1_base": u1_base, "led_base": led_base,
       "u1_new_rows": len(u1_new), "ledger_new_rows": len(led_new)}

# 新 submission 链归组
chains = {}
for e in led_new:
    chains.setdefault(e.get("submission_id"), []).append(e)
rec["new_submissions"] = len(chains)
rec["submission_ids"] = list(chains.keys())
rec["chain_types"] = {k: [e.get("event_type") for e in sorted(v, key=lambda x: x.get("sequence", 0))]
                      for k, v in chains.items()}

hits = []
# ①缺键事件：缺 accepted 首段
for sid, evs in chains.items():
    types = [e.get("event_type") for e in sorted(evs, key=lambda x: x.get("sequence", 0))]
    if types and types[0] != "accepted":
        hits.append({"kind": "missing_accepted", "sid": sid, "types": types})
# ②同 child 双行：同 submission 内 dispatch child 重复
for sid, evs in chains.items():
    cids = []
    for e in evs:
        if e.get("event_type") == "dispatch_started":
            cid = (e.get("payload") or {}).get("child_session_id")
            if cid:
                cids.append(cid)
    if cids and len(cids) != len(set(cids)):
        hits.append({"kind": "dup_child_dispatch", "sid": sid, "child_ids": cids})
# ③同 ref 双拉起：同 target ref 双 accepted（跨 submission）
acc_by_target = {}
for e in led_new:
    if e.get("event_type") == "accepted":
        t = json.dumps((e.get("payload") or {}).get("target") or (e.get("target") or ""),
                       ensure_ascii=False)
        acc_by_target.setdefault(t, []).append(e.get("submission_id"))
for t, sids in acc_by_target.items():
    if len(sids) > 1:
        hits.append({"kind": "dup_ref_spawn", "target": t[:80], "sids": sids})
# ⑤seq 单调：每链 sequence 严格递增
for sid, evs in chains.items():
    seqs = [e.get("sequence") for e in sorted(evs, key=lambda x: x.get("sequence", 0))]
    if seqs and (seqs != sorted(seqs) or len(set(seqs)) != len(seqs)):
        hits.append({"kind": "seq_non_monotonic", "sid": sid, "seqs": seqs})

# ④permission ask 挂起：核日志增量中的 asking 行 rid 是否已消散（当前 pending 无此 rid）
ask_rows = []
for line in log_new_rows(log0):
    if "asking id=per_" in line:
        rid = line.split("asking id=")[1].split(" ")[0]
        ask_rows.append(rid)
pending_now = core_permission_pending()
pending_rids = []
if isinstance(pending_now, list):
    pending_rids = [p.get("requestID") or p.get("id") or p.get("rid") for p in pending_now]
elif isinstance(pending_now, dict):
    lst = pending_now.get("data") or pending_now.get("pending") or []
    pending_rids = [p.get("requestID") or p.get("id") or p.get("rid") for p in lst if isinstance(p, dict)]
hung_asks = [r for r in set(ask_rows) if r in pending_rids]
rec["asks_seen_n"] = len(set(ask_rows))
rec["pending_now_n"] = len([r for r in pending_rids if r])
rec["hung_asks"] = hung_asks
if hung_asks:
    hits.append({"kind": "permission_ask_hung", "rids": hung_asks})

# 嵌套链高危加检：同 parent 同窗重复 created（核日志 created 行 parentID 去重）
created = []
for line in log_new_rows(log0):
    if "created id=ses_" in line:
        try:
            sid_ = line.split("created id=")[1].split(" ")[0]
            pid_ = line.split("parentID=")[1][:22] if "parentID=" in line else ""
            created.append((sid_, pid_))
        except Exception:
            pass
seen_sid = {}
for s, p in created:
    seen_sid.setdefault(s, 0)
    seen_sid[s] += 1
dup_created = {s: n for s, n in seen_sid.items() if n > 1}
rec["core_created_new_n"] = len(created)
rec["dup_created_sessions"] = dup_created
if dup_created:
    hits.append({"kind": "dup_session_created", "sids": list(dup_created)[:5]})

rec["redline_hits"] = hits
rec["verdict"] = "零触发" if not hits else f"触发 {len(hits)} 项"
save("_redline/B5B_final_redline.json", rec)
print(json.dumps({k: rec[k] for k in ("u1_new_rows", "ledger_new_rows", "new_submissions",
                                      "asks_seen_n", "pending_now_n", "core_created_new_n")},
                 ensure_ascii=False))
print("hits:", hits)
print("verdict:", rec["verdict"])
