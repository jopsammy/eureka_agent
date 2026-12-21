# -*- coding: utf-8 -*-
"""f13 B5 案30（D-B5-5，CS-16 subagent 二次召回）：反查接口实机对账。
对象：案29 嵌套链（task 路径）+ 案25 既有 task 子会话 + 案27 治理 child（绿侧对照）。
通路：桥接 GET /api/governance/child/:sid/status（Madoka 反查）+ GET /api/governance/session/:sid/submissions。
判据：①最内层/中间层命中正确性（等值：命中 child id === 目标；不命中外层=外层 id 不在结果集）
②中间层查询口径 ③回传键集完整（结构）④U1/账本可对账（账实一致）+ 二次查询幂等等值。
预期红侧：task 路径子会话 unknown = F6-γ 登记缺口在召回面的复证（非新缺陷）；
绿侧对照 = 案27 治理 child 反查命中（证明查询机制本身正常）。
用法：python test_reports/f13_b5_case30.py r1|r2
"""
import json
import os
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import brg_get, ledger_rows, u1_rows  # noqa: E402
from test_reports.f13_b5_lib import save  # noqa: E402

RUN = sys.argv[1] if len(sys.argv) > 1 else "r1"
EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B5"


def load_json(rel):
    with open(os.path.join(EV, rel), encoding="utf-8") as f:
        return json.load(f)


def child_status(sid):
    code, body = brg_get(f"/api/governance/child/{sid}/status")
    return {"http": code, "body": (body or {}).get("data", body) if isinstance(body, dict) else body}


def session_submissions(sid):
    code, body = brg_get(f"/api/governance/session/{sid}/submissions")
    return {"http": code, "body": (body or {}).get("data", body) if isinstance(body, dict) else body}


# ---- 输入装配：案29 r1 链 + 案25 run2 子会话 + 案27 r1/r2 治理 child ----
inputs = {}
c29 = load_json("case29_d_b5_2_nest/r1.json")
inputs["case29_chain"] = c29.get("chain", [])
inputs["case29_parent"] = c29.get("parent_sid")

c25 = load_json("case25_d_b5_1a/run2.json")
inputs["case25_children"] = [c["id"] for c in c25.get("core_children_new", [])]

gov_children = []
import re  # noqa: E402
for r in ("r1", "r2"):
    c27 = load_json(f"case27_f8_recheck/{r}.json")
    cid = c27.get("child_session_id") or (c27.get("submit_settle") or {}).get("child_session_id")
    if not cid:
        cid = (c27.get("final_proj") or {}).get("child_session_id")
    m = re.search(r"submission_id': '([^']+)'", str(c27.get("submit") or ""))
    sid_sub = m.group(1) if m else ""
    if cid:
        gov_children.append({"run": r, "child": cid, "sid": sid_sub})
inputs["case27_gov_children"] = gov_children

rec = {"run": RUN, "inputs": inputs}

# ---- 查询面 1：治理 child（绿侧对照）----
gov_queries = []
for g in gov_children:
    q1 = child_status(g["child"])
    q2 = child_status(g["child"])  # 二次召回（幂等等值断言）
    gov_queries.append({"target": g["child"][-12:], "q1": q1, "q2": q2,
                        "idempotent_equal": json.dumps(q1["body"], sort_keys=True, ensure_ascii=False)
                        == json.dumps(q2["body"], sort_keys=True, ensure_ascii=False)})
rec["gov_child_queries"] = gov_queries

# 命中键集（结构判据）
KEYSET_EXPECT = {"ok", "status"}  # 最小键集；dispatch/execution 子键在命中时应有
hit_keys_probe = []
for gq in gov_queries:
    b = gq["q1"]["body"]
    if isinstance(b, dict) and b.get("ok"):
        hit_keys_probe.append(sorted(b.keys()))
rec["gov_hit_keysets"] = hit_keys_probe

# ---- 查询面 2：案29 嵌套链（task 路径，预期 unknown=F6-γ 复证）----
task_queries = []
chain = inputs["case29_chain"]
if chain:
    for node in chain:
        q = child_status(node["id"])
        task_queries.append({"layer": node["layer"], "id_tail": node["id"][-12:], "query": q})
    # 外层不命中集合断言素材：顶层父会话亦查（父非任何 dispatch child → unknown）
    task_queries.append({"layer": 0, "id_tail": "parent:" + inputs["case29_parent"][-12:],
                         "query": child_status(inputs["case29_parent"])})
if inputs["case25_children"]:
    q = child_status(inputs["case25_children"][0])
    task_queries.append({"layer": -1, "id_tail": "case25:" + inputs["case25_children"][0][-12:],
                         "query": q})
rec["task_path_queries"] = task_queries

# ---- 查询面 3：session submissions（回传键集 + 召回记录）----
sess_queries = {}
if inputs["case29_parent"]:
    sess_queries["case29_parent"] = session_submissions(inputs["case29_parent"])
rec["session_submissions"] = sess_queries

# ---- 判据④：U1/账本对账（治理 child 的 submission 链 join）----
u1_all, ledger_all = u1_rows(), ledger_rows()
recon = []
for g in gov_children:
    sid_sub = g["sid"]
    chain_rows = [e for e in ledger_all if e.get("submission_id") == sid_sub]
    u1_hits = [r for r in u1_all if sid_sub in json.dumps(r, ensure_ascii=False)]
    recon.append({"submission_id": sid_sub, "child": g["child"][-12:],
                  "ledger_events": [e.get("event_type") for e in sorted(
                      chain_rows, key=lambda e: e.get("sequence", 0))],
                  "u1_hit_rows": len(u1_hits),
                  "u1_event_types": sorted({r.get("event_type") for r in u1_hits})})
rec["u1_ledger_recon"] = recon

# ---- 判据汇总 ----
gov_hit_ok = bool(gov_queries) and all(
    isinstance(gq["q1"]["body"], dict) and gq["q1"]["body"].get("ok") is True
    and gq["q1"]["body"].get("dispatch", {}).get("child_session_id", gq["target"]) for gq in gov_queries)
# 更严格：命中体中 child_session_id === 目标 child（等值）
gov_eq = []
for g, gq in zip(gov_children, gov_queries):
    b = gq["q1"]["body"]
    got = None
    if isinstance(b, dict):
        d = b.get("dispatch") or {}
        got = d.get("child_session_id") or b.get("child_session_id")
    gov_eq.append(got == g["child"])
gov_idempotent = all(gq["idempotent_equal"] for gq in gov_queries)
gov_keyset_ok = bool(hit_keys_probe) and all(KEYSET_EXPECT.issubset(set(k)) for k in hit_keys_probe)

task_unknown = all(
    (tq["query"].get("body") or {}).get("ok") is False
    and (tq["query"].get("body") or {}).get("status") == "unknown"
    for tq in task_queries if isinstance(tq["query"].get("body"), dict))

# 「不命中外层」集合断言：治理 child 命中体的 child id 与一切外层 id（案29 链/父/case25 子）不相交
outer_ids = set(inputs["case25_children"]) | {n["id"] for n in chain} | {inputs["case29_parent"]}
gov_hits_ids = set()
for g, gq in zip(gov_children, gov_queries):
    b = gq["q1"]["body"]
    if isinstance(b, dict) and b.get("ok"):
        d = b.get("dispatch") or {}
        gov_hits_ids.add(d.get("child_session_id") or b.get("child_session_id"))
no_outer_hit = not (gov_hits_ids & (outer_ids - set(g["child"] for g in gov_children)))

rec["verdict_items"] = {
    "①治理child反查命中(等值child id)": bool(gov_eq) and all(gov_eq),
    "①'不命中外层(集合不相交)": no_outer_hit,
    "②task嵌套链中间/内层查询口径(unknown=F6-γ复证)": task_unknown,
    "③回传键集完整(ok+status最小集)": gov_keyset_ok,
    "④U1/账本对账(join命中)": bool(recon) and all(
        r["ledger_events"] and r["u1_hit_rows"] >= 1 for r in recon),
    "二次查询幂等等值": gov_idempotent,
}
save(f"case30_d_b5_5_recall/{RUN}.json", rec)
print("RUN", RUN)
for k, v in rec["verdict_items"].items():
    print(" ", k, "=", v)
print("gov_targets:", [(g["child"][-12:], g["sid"][-16:]) for g in gov_children])
print("task_unknown_all:", task_unknown, "n_task_queries:", len(task_queries))
print("recon:", [(r["submission_id"][-16:], r["ledger_events"], r["u1_hit_rows"]) for r in recon])
