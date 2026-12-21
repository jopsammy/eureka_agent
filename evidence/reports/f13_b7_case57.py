# -*- coding: utf-8 -*-
"""f13 B7 案57（X-4 二次召回×嵌套）：嵌套子会话（task 路径 ≥2 层）的结论反查。

对象组：
  A) task 嵌套链（LEVEL(3) 递归委派 → L1/L2 两层子会话，案29 工艺：
     层数=委派动词嵌套数，多 ask=rid 去重 + 日志基线滚动）
  B) 治理路径子会话（GN-004 型直投，对照组——绿侧证明查询机制本身正常）

反查通路：桥接 GET /api/governance/child/:sid/status（Madoka 反查，案30 器械）。

判据（八类）：
  ① 等值：治理 child 反查命中体 dispatch.child_session_id === 目标
  ② 集合（不相交）：命中体 id 与 task 链全部 id（含父）零交集；task 链/父
     反查全 unknown（F6-γ 零登记投影——B5 案30 已复证，非新缺陷）
  ③ 等值（幂等）：同目标二次反查响应逐字节等值
  ④ 结构：核 /session 真值链 parentID 逐层精确（反查对象的身份前提）
用法：python test_reports/f13_b7_case57.py r1|r2
"""
import json
import random
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import ledger_rows, log_size, u1_rows  # noqa: E402
from test_reports.f13_b4b_lib import (  # noqa: E402
    active_eureka_session, chain_machine_check, envelope_schema_check,
    poll_status, reply as gov_reply, submit_direct,
)
from test_reports.f13_b5_lib import core_children_of, core_permission_reply, wait_ask  # noqa: E402
from test_reports.f13_b7_lib import child_status, is_unknown, recall_hit_id, save  # noqa: E402
from test_reports.f13_b3_lib import now_ms  # noqa: E402

RUN = sys.argv[1] if len(sys.argv) > 1 else "r1"
RAND = random.randint(10**6, 10**7 - 1)
MK = f"f13-c57-{RAND}"

parent = active_eureka_session()

# 嵌套链 prompt（LEVEL(3)：3 个委派动词 → L1/L2 两层子会话；最内层读 STARTUP 首行）
INNER = (f"读 d:/eureka_agent/STARTUP.md 的第 1 行并只回复该行内容，"
         f"同时在回复开头带上标记 {MK}-L2，不做任何其他事")
prompt = (
    f"用 task 工具委派一个 eureka 类型子代理执行以下任务（原样传达）："
    f"「用 task 工具委派一个 eureka 类型子代理执行以下任务（原样传达）："
    f"「{INNER}」并把它的结果原样返回。」并把它的结果原样返回。"
)

rec = {"run": RUN, "rand": RAND, "mk": MK, "parent": parent, "prompt": prompt}

# ---------- A) task 嵌套链 ----------
u1_n0, led_n0 = len(u1_rows()), len(ledger_rows())
from test_reports.f13_b4_lib import brg_post  # noqa: E402
t0 = now_ms()
_code, _body = brg_post(f"/api/session/{parent}/prompt",
                        {"prompt": {"text": prompt}, "agent": "eureka"}, timeout=60)
rec["fire"] = {"http": _code, "body": str(_body)[:120]}

# 逐层 ask → reply once（案29 工艺：reply 后刷新 log_size 再等下一层）
asks = []
log_s = log_size()
for i in range(2):
    a = wait_ask(log_s, permission="task", timeout=240)
    if not a:
        asks.append({"layer": i + 1, "found": False})
        break
    r = core_permission_reply(a["rid"], "once", f"f13 B7 案57 批准 L{i+1} 委派（{MK}）")
    asks.append({"layer": i + 1, "found": True, "rid": a["rid"],
                 "reply": str(r)[:80]})
    log_s = log_size()
    time.sleep(2)
rec["task_asks"] = asks

# 等顶层 task_result（链完成的标志）
from test_reports.f13_b4_lib import db_parts  # noqa: E402
top_done = False
deadline = time.time() + 420
while time.time() < deadline:
    tasks = [p for p in db_parts(parent) if p.get("tool") == "task"]
    last_out = ""
    if tasks:
        st = tasks[-1].get("state") or {}
        if isinstance(st, str):
            try:
                st = json.loads(st)
            except Exception:
                st = {}
        last_out = str(st.get("output") or "")
        if "task_result" in last_out and st.get("status") not in ("running", "pending"):
            top_done = True
            break
    time.sleep(5)
rec["top_task_done"] = top_done
rec["top_task_output_excerpt"] = last_out[:300]

# 链真值：核 /session parentID 逐层
l1s = core_children_of(parent, t0_ms=t0, slack=3000)
l1 = l1s[0]["id"] if l1s else ""
l2s = core_children_of(l1, t0_ms=t0, slack=3000) if l1 else []
l2 = l2s[0]["id"] if l2s else ""
rec["chain"] = {"parent": parent, "L1": l1, "L2": l2,
                "l1_meta": l1s[:1], "l2_meta": l2s[:1]}
chain_ok = bool(l1 and l2)

# ---------- B) 治理对照组（GN-004 型直投） ----------
sub = f"f13b7-c57-ctr-{RAND}"
env = {"submission_type": "GN-004", "submission_id": sub,
       "initiator": "f13-infra-sweep-B7-case57", "target": "d:/eureka_agent/STARTUP.md",
       "what": f"独立核验 STARTUP.md 首行（对照组，rand={RAND}）",
       "why": "f13 B7 案57：X-4 治理路径反查对照组",
       "excluded_alternatives": ["静态审查"],
       "evidence_refs": ["d:/eureka_agent/STARTUP.md"],
       "probe_instructions": [f"只读审查：用 read 工具读取 d:/eureka_agent/STARTUP.md 前 5 行，"
                              f"确认首行含「STARTUP」后给出结论：通过"],
       "session_id": parent}
ok_env, issues, _ = envelope_schema_check(env)
rec["env_check"] = {"pass": ok_env, "issues": issues}
rec["submit"] = str(submit_direct(env))[:180]
ok_aw, _ = poll_status(sub, lambda x: x.get("status") == "awaiting_human",
                       timeout=60, interval=2)
rec["awaiting_seen"] = ok_aw
rec["gov_reply"] = str(gov_reply(sub, "allow", f"f13 B7 案57 批准对照组（{MK}）"))[:120]
ok_fin, proj_fin = poll_status(sub, lambda x: str(x.get("status") or "").startswith("execution_"),
                               timeout=420, interval=4)
gov_child = ((proj_fin or {}).get("dispatch") or {}).get("child_session_id") or ""
rec["gov_child"] = gov_child
rec["gov_final_status"] = (proj_fin or {}).get("status")

# ---------- 反查面 ----------
queries = []

def q(tag, sid):
    q1 = child_status(sid)
    q2 = child_status(sid)
    hit = recall_hit_id(q1["body"])
    queries.append({"tag": tag, "id": sid,
                    "q1": q1, "q2": q2,
                    "hit_id": hit,
                    "unknown": is_unknown(q1["body"]),
                    "idempotent_equal": json.dumps(q1["body"], sort_keys=True,
                                                   ensure_ascii=False)
                    == json.dumps(q2["body"], sort_keys=True, ensure_ascii=False)})
    return hit

gov_hit = q("gov_child", gov_child) if gov_child else None
task_hits = []
if chain_ok:
    q("task_L1", l1)
    q("task_L2", l2)
q("task_parent", parent)
rec["queries"] = queries

# ---------- 判据 ----------
task_ids = {x for x in (l1, l2, parent) if x}
gov_eq = bool(gov_hit) and gov_hit == gov_child
no_outer = True
if gov_hit:
    no_outer = not ({gov_hit} & (task_ids - ({gov_child} if gov_child else set())))
task_unknown_all = all(item["unknown"] for item in queries if item["tag"].startswith("task"))
idem_all = all(item["idempotent_equal"] for item in queries)

rec["verdict_items"] = {
    "④核链真值parentID逐层(结构,前提)": chain_ok,
    "①治理child反查命中==目标(等值)": gov_eq,
    "①'命中体与task链/父零交集(集合)": no_outer,
    "②task链+父反查全unknown(F6-γ投影)": task_unknown_all,
    "③二次反查幂等等值(等值)": idem_all,
    "对照面execution_succeeded": (proj_fin or {}).get("status") == "execution_succeeded",
}

save(f"case57_x4_nested_recall/{RUN}.json", rec)
print("RUN", RUN, "MK", MK)
print("chain:", parent[-8:], "->", l1[-8:] if l1 else None, "->", l2[-8:] if l2 else None)
print("gov_child:", gov_child[-12:] if gov_child else None)
for k, v in rec["verdict_items"].items():
    print(" ", k, "=", v)
for item in queries:
    print(" q:", item["tag"], item["id"][-8:], "hit=", (item["hit_id"] or "-")[-8:],
          "unknown=", item["unknown"], "idem=", item["idempotent_equal"])
