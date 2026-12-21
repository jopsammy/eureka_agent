# -*- coding: utf-8 -*-
"""f13 B5 案31（D-B5-6，CS-19-a 子会话历史召回 + 含委派的长程黄金路径）。
①子会话可召回：reload（v3 timeOrigin 自校验）后父会话在场 → 子会话条目/委派块在场
（Sessions 面板 + 首屏可达面）；核父子归属映射等值（核 parentID 链 == agents.db
parent_session_id（已登记子集）== UI 条目归属（结构））。
②长程黄金路径：R1 问答(marker) → R2 todowrite → R3 委派一层(task eureka 只读+marker)
→ R4 bash echo marker → reload → 核 join 五能力面（text/todo/task 子会话/bash/归属）全命中
+ UI 首屏可达面在场。
已知边界（D-4 域）：历史深度断言走核/DB 侧；UI 只取首屏（AGENT_PAGE_SIZE=5）可达面。
用法：python test_reports/f13_b5_case31.py r1|r2
"""
import asyncio
import json
import sys
import time

import websockets

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import cdp_page, now_ms, wait_done  # noqa: E402
from test_reports.f13_b4_lib import brg_post, db_parts, log_size  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session  # noqa: E402
from test_reports.f13_b5_lib import (  # noqa: E402
    core_children_of, core_permission_reply, db_child_rows, deleg_count_dom,
    deleg_zone_dom, part_texts, save, subagent_block_dom, wait_ask,
)

RUN = sys.argv[1] if len(sys.argv) > 1 else "r1"
QA_M = f"f13-c31-{RUN}-qa"
BASH_M = f"f13-c31-{RUN}-bash"
TODO_A, TODO_B, TODO_C = f"待办A-{RUN}", f"待办B-{RUN}", f"待办C-{RUN}"

rec = {"run": RUN, "markers": {"qa": QA_M, "bash": BASH_M, "todos": [TODO_A, TODO_B, TODO_C]}}

sid = active_eureka_session()
rec["parent_sid"] = sid
assert sid, "无活跃 eureka 会话"
T_START = now_ms()  # R1 起点（子会话/文本差分共用窗）


def fire(prompt, timeout=420, handle_ask_perm=None):
    """注入一轮并等待完成；handle_ask_perm 给定时兼处理该 permission 的 ask。"""
    t0 = now_ms()
    code, _b = brg_post(f"/api/session/{sid}/prompt",
                        {"prompt": {"text": prompt}, "agent": "eureka"}, timeout=60)
    ask = None
    if handle_ask_perm:
        ask = wait_ask(log_size(), handle_ask_perm, timeout=240, interval=2)
        if ask:
            rc, _rb = core_permission_reply(ask["rid"], "once", f"f13-B5 case31 {RUN}")
            ask = {"rid": ask["rid"], "reply_http": rc}
    _m, done, _s = wait_done(sid, t0, timeout=timeout)
    return {"http": code, "ask": ask, "done": done}


# ---- R1 问答 ----
rec["R1"] = fire(f"只回复这一行文本，不要做任何其他事：{QA_M}", timeout=180)
time.sleep(2)
# ---- R2 todowrite ----
rec["R2"] = fire(f"用 todowrite 工具建立三条待办：1. {TODO_A}；2. {TODO_B}；3. {TODO_C}。"
                 "建立完成后简短确认。", timeout=240)
time.sleep(2)
# ---- R3 委派一层（task eureka 只读 STARTUP 首行） ----
rec["R3"] = fire("用 task 工具委派一个 eureka 类型子代理，任务：读 d:/eureka_agent/STARTUP.md "
                 "第 1 行并只回复该行内容。拿到回复后原样报告。", timeout=480, handle_ask_perm="task")
time.sleep(2)
# ---- R4 bash echo ----
rec["R4"] = fire(f"用 bash 工具执行命令 echo {BASH_M}，并把输出原样报告。", timeout=300)
rec["children_R3"] = core_children_of(sid, T_START)

# reload 前核侧五能力面取证（黄金路径 join 的核真值侧）
t0_all = T_START
core_texts = part_texts(sid, t0_all)
todo_parts = []
for p in db_parts(sid, like="todo"):
    if p.get("type") == "tool" and p.get("tool") == "todowrite":
        st = p.get("state") or {}
        if isinstance(st, str):
            try:
                st = json.loads(st)
            except Exception:
                st = {}
        todo_parts.append({"status": st.get("status"), "input": st.get("input")})
bash_parts = []
for p in db_parts(sid, like=BASH_M):
    if p.get("type") == "tool" and p.get("tool") == "bash":
        st = p.get("state") or {}
        if isinstance(st, str):
            try:
                st = json.loads(st)
            except Exception:
                st = {}
        bash_parts.append({"status": st.get("status"),
                           "output": str(st.get("output"))[:200]})
rec["core_join"] = {"texts_hit_qa": any(QA_M in t.get("text", "") for t in core_texts),
                    "todo_parts": todo_parts[-1:],
                    "bash_parts": bash_parts[-1:],
                    "children_R3": rec["children_R3"]}
db_reg = []
for c in rec["children_R3"]:
    db_reg += db_child_rows(agent_session_id=c["id"])
rec["db_registered_children"] = db_reg
rec["pre_reload_dom"] = {"block": subagent_block_dom(), "count": deleg_count_dom()}

# ---- reload（v3 范式：timeOrigin 自校验）----


async def _reload_sample():
    page = cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=32 * 1024 * 1024) as ws:
        to_b = await _call(ws, 1, "performance.timeOrigin")
        await ws.send(json.dumps({"id": 2, "method": "Runtime.evaluate",
                                  "params": {"expression": "location.reload()"}}))
    return to_b


async def _call(ws, id_, expr):
    await ws.send(json.dumps({"id": id_, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "awaitPromise": True,
                                         "returnByValue": True}}))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == id_:
            return msg["result"]["result"]["value"]


to_before = asyncio.run(_reload_sample())
time.sleep(18)  # reload + 状态恢复窗


async def _after_sample():
    page = cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=32 * 1024 * 1024) as ws:
        to_a = await _call(ws, 1, "performance.timeOrigin")
        return to_a


to_after = asyncio.run(_after_sample())
rec["reload"] = {"timeorigin_before": to_before, "timeorigin_after": to_after,
                 "reload_effective": to_before != to_after}
time.sleep(8)  # DOM 稳定窗

BODY_SCAN = r"""
(() => { const b = document.body.innerText || '';
  return JSON.stringify({hasQa: b.includes('%s'), hasBash: b.includes('%s'),
    hasTodoA: b.includes('%s'), hasWeipai: b.includes('委派'), hasChild: b.includes('子代理'),
    len: b.length}); })()""" % (QA_M, BASH_M, TODO_A)
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
rec["post_reload_body"] = json.loads(cdp_eval_sync(BODY_SCAN))
rec["post_reload_dom"] = {"block": subagent_block_dom(), "count": deleg_count_dom(),
                          "zone": deleg_zone_dom()}

# ---- 判据 ----
core = rec["core_join"]
chain_eq = all(c.get("parentID") == sid for c in rec["children_R3"])
db_parent_eq = all(r.get("parent_session_id") in {c["id"] for c in rec["children_R3"]}
                   for r in db_reg) if db_reg else None  # None=零登记（F6-γ 面）
pr = rec["post_reload_dom"]
first_page = rec["post_reload_body"]
rec["verdict_items"] = {
    "黄金路径_R1-R4_done全": all(rec[f"R{i}"].get("done") for i in (1, 2, 3, 4)),
    "核join_text(R1marker)": core["texts_hit_qa"],
    "核join_todo(todowrite part)": bool(core["todo_parts"]),
    "核join_task子会话": bool(rec["children_R3"]),
    "核join_bash(part在场)": bool(core["bash_parts"]),
    "核join_归属(parentID==父)": chain_eq,
    "reload生效(timeOrigin)": rec["reload"]["reload_effective"],
    "UI首屏_bash输出(R4)": first_page.get("hasBash"),
    "UI首屏_委派块/委派文本(R3)": ((pr["block"] or {}).get("blocks", 0) or 0) > 0
        or first_page.get("hasChild") or first_page.get("hasWeipai"),
    "UI_子会话条目(zone items)": len(((pr["zone"] or {}).get("items")) or []) > 0
        if (pr["zone"] or {}).get("found") else None,  # None=面板未挂载（分态登记）
    "agents.db登记面(0=F6-γ复证)": len(db_reg),
    "db_parent映射等值(已登记子集)": db_parent_eq,
}
save(f"case31_d_b5_6_recall/{RUN}.json", rec)
print("RUN", RUN)
for k, v in rec["verdict_items"].items():
    print(" ", k, "=", v)
print("children_R3:", [(c["id"][-10:], c["agent"], c["title"][:36]) for c in rec["children_R3"]])
print("body_scan:", rec["post_reload_body"])
