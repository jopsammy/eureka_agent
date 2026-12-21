# -*- coding: utf-8 -*-
"""f13 B5 案29（D-B5-2，CS-13 嵌套委派）：task-in-task 多层链实机（H5 已生效）。
r1/r2 = 3 层链（父→L1→L2→L3，最内层读 STARTUP.md 首行）；r3 = 4 层变体（再加一层）。
判据：①核 session id 集 + parentID 链逐层正确（账实一致）②各层 agent==eureka（等值）
③最内层回复沿链回传到顶层 task_result（等值）④零 depth limit 错误（集合差集空）
⑤UI 首屏委派块/Sessions 面板条目（结构，首屏可达面）⑥agents.db 登记面（D1 终态口径：
每层 task 子会话应有登记行——核镜像登记，缺行即红）。
用法：python test_reports/f13_b5_case29.py r1|r2|r3
"""
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import messages, now_ms, wait_done  # noqa: E402
from test_reports.f13_b4_lib import brg_post, ledger_rows, log_new_rows, log_size, u1_rows  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session  # noqa: E402
from test_reports.f13_b5_lib import (  # noqa: E402
    badge_count, cdp_eval_sync, core_children_of, core_permission_reply,
    db_child_rows, db_counts, deleg_count_dom, deleg_zone_dom, log_asks, save,
    subagent_block_dom, task_parts, wait_ask,
)

RUN = sys.argv[1] if len(sys.argv) > 1 else "r1"
DEPTH = 3 if RUN in ("r1", "r2") else 4  # r3 = 4 层变体
MARKER = f"B5-C29-{RUN}"
# 递归链构造：LEVEL(n) 含 (n-1) 个「委派」动词 → 产生 (n-1) 层子会话。
# 期望 DEPTH 层子会话 → prompt = LEVEL(DEPTH+1)。
# 教训（r0_form2/r0_form2b 两轮实证）：LEVEL(3) 只产生 2 层；层数=动词数，非递归深度。
LEAF = "读 d:/eureka_agent/STARTUP.md 第 1 行并原样返回，不做任何其他事"


def level_task(n):
    if n <= 1:
        return LEAF
    return ("用 task 工具委派一个 eureka 子代理执行：「" + level_task(n - 1)
            + "」并原样返回它的结果")


PROMPT = level_task(DEPTH + 1)

rec = {"run": RUN, "depth": DEPTH, "marker": MARKER, "prompt": PROMPT}
rec["baseline"] = {"u1_rows": len(u1_rows()), "ledger_rows": len(ledger_rows()),
                   "badge": badge_count(), "db": db_counts(), "log_size": log_size()}

sid = active_eureka_session()
rec["parent_sid"] = sid
assert sid, "无活跃 eureka 会话"

t0 = now_ms()
log0 = rec["baseline"]["log_size"]
code, body = brg_post(f"/api/session/{sid}/prompt",
                      {"prompt": {"text": PROMPT}, "agent": "eureka"}, timeout=60)
rec["inject"] = {"http": code, "t0": t0}

# 逐层 ask → reply（每层一个 task permission ask；rid 去重，基线滚动）
handled, asks = set(), []
cur_base = log0
deadline = time.time() + 600
while len(asks) < DEPTH and time.time() < deadline:
    ask = wait_ask(cur_base, "task", timeout=max(60, int(deadline - time.time())), interval=2)
    if not ask:
        break
    if ask["rid"] in handled:
        cur_base = log_size()
        continue
    handled.add(ask["rid"])
    rc, rb = core_permission_reply(ask["rid"], "once", f"f13-B5 case29 {RUN} L{len(asks)+1} 批准")
    asks.append({"rid": ask["rid"], "layer": len(asks) + 1, "reply_http": rc})
    cur_base = log_size()  # 滚动基线：只扫此后新 ask
rec["asks"] = asks
rec["asks_seen"] = len(asks)

msgs, done, _snaps = wait_done(sid, t0, timeout=480)
rec["parent_done"] = done

# 判据①②：逐层核子会话链（parentID 链 + agent 等值）
chain, cur = [], sid
for i in range(DEPTH):
    kids = core_children_of(cur, t0)
    rec[f"L{i+1}_raw"] = kids
    if not kids:
        break
    k = kids[0]
    chain.append({"layer": i + 1, "id": k["id"], "agent": k["agent"],
                  "parentID": k["parentID"], "title": k["title"]})
    cur = k["id"]
rec["chain"] = chain

# 最内层回复取证 + 沿链回传取证（每层 assistant 末条 + 顶层 task_result）
inner_texts = []
if chain:
    inner = chain[-1]
    try:
        im = messages(inner["id"])
        inner_texts = [(p.get("text") or "")[:200] for m in im
                       if (m.get("info") or {}).get("role") == "assistant"
                       for p in m.get("parts", []) if p.get("type") == "text" and (p.get("text") or "").strip()]
    except Exception as e:
        inner_texts = [f"ERR {str(e)[:100]}"]
rec["inner_assistant_texts"] = inner_texts[:3]

layer_passback = []
for node in chain:
    try:
        lm = messages(node["id"])
        tail = [(p.get("text") or "")[:200] for m in lm
                if (m.get("info") or {}).get("role") == "assistant"
                for p in m.get("parts", []) if p.get("type") == "text" and (p.get("text") or "").strip()]
        layer_passback.append({"layer": node["layer"], "id_tail": node["id"][-10:],
                               "assistant_tail": tail[-2:]})
    except Exception as e:
        layer_passback.append({"layer": node["layer"], "err": str(e)[:100]})
rec["layer_passback"] = layer_passback

tp = task_parts(sid)
rec["task_parts_top"] = tp[-2:]

# 判据④：depth 错误行差集
depth_errs = [l[:280] for l in log_new_rows(log0) if "depth limit" in l.lower()]
rec["depth_error_lines"] = depth_errs

# 判据⑥：agents.db 登记面（D1 重判（2026-09-25，变更档 模块0-20260925-02）：懒登记口径已否决，
# 终态口径=核有的 cherry 也应有——预期每层 task 子会话均有登记行，缺行即红）
db_rows = []
for node in chain:
    db_rows += db_child_rows(agent_session_id=node["id"])
rec["db_chain_rows"] = db_rows
rec["db_counts_after"] = db_counts()

# 判据⑤：UI 首屏可达面（委派块锚点 + Sessions 面板分态）
rec["ui_dom"] = {"subagent_block": subagent_block_dom(),
                 "deleg_count": deleg_count_dom(),
                 "zone": deleg_zone_dom()}
rec["badge_after"] = badge_count()

# ---- 判据汇总 ----
chain_ok = len(chain) == DEPTH
parent_chain_ok = all(
    (chain[i]["parentID"] == sid if i == 0 else chain[i]["parentID"] == chain[i - 1]["id"])
    for i in range(len(chain))) and chain_ok
agent_ok = chain_ok and all(c["agent"] == "eureka" for c in chain)
inner_blob = " ".join(inner_texts)
inner_marker_hit = ("STARTUP" in inner_blob) and ("启动与重启指南" in inner_blob)
top_blob = " ".join(str(p.get("output")) for p in tp) + " " + \
    " ".join(str(l.get("assistant_tail")) for l in layer_passback) + " " + \
    " ".join(str(l) for l in (layer_passback[0]["assistant_tail"] if layer_passback else []))
top_marker_hit = ("STARTUP" in top_blob) and ("启动与重启指南" in top_blob)

rec["verdict_items"] = {
    "①链完整(session集+parentID逐层)": parent_chain_ok,
    "②各层agent==eureka": agent_ok,
    "③最内层回复含STARTUP首行": inner_marker_hit,
    "③'回传到顶层(task_result/首层文本)": top_marker_hit,
    "④零depth_limit错误行": not depth_errs,
    "asks_seen==DEPTH": len(asks) == DEPTH,
    "all_reply_200": all(a["reply_http"] == 200 for a in asks) if asks else False,
    "parent_done": done,
    "⑤UI首屏委派块>0": ((rec["ui_dom"]["subagent_block"] or {}).get("blocks", 0) or 0) > 0,
    "⑥agents.db链登记(预期=链长,D1核镜像)": bool(chain) and len(db_rows) == len(chain),
}
save(f"case29_d_b5_2_nest/{RUN}.json", rec)
print("RUN", RUN, "depth", DEPTH)
for k, v in rec["verdict_items"].items():
    print(" ", k, "=", v)
print("chain:", [(c["layer"], c["id"][-10:], c["agent"], c["parentID"][-10:]) for c in chain])
print("inner_texts:", inner_texts[:2])
print("asks:", len(asks), "depth_errs:", len(depth_errs), "db_rows:", len(db_rows))
