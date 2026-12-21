# -*- coding: utf-8 -*-
"""f13 B7 案58（X-5 待办×子会话）：子 agent（task 路径 eureka）的 todowrite
权限默认 deny——二值判据：实机权限求值结果 === 期望值（默认 deny）。

配置依据（只读勘察，判「按设计放行」时的可复算前提）：
  - opencode task.ts:143-149 childToolDenies：子 agent 无 todowrite 规则时注入
    {permission:"todowrite", pattern:"*", action:"deny"}
  - agent/subagent-permissions.ts:19-26 deriveSubagentSessionPermission：同语义
    （session permission 注入，merge 在 agent.permission 之后 → findLast 命中）
  - permission/index.ts:28-33：findLast 末条命中者胜
  - agent/agent.ts:119 内建 defaults {"*":"allow"}（无 deny 注入时的放行源——
    案56 r1 治理路径 GN-004 实测 allow 即此源，变因对照面）
  - ~/.config/opencode/opencode.json eureka 权限面：无 todowrite 规则

机判面：核日志 evaluated 行 action.action + L1 part todowrite 求值态 + pending
零 todowrite 挂起 + 核 DB permission 表差分。
用法：python test_reports/f13_b7_case58.py r1|r2
"""
import json
import random
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import db_parts, log_new_rows, log_size, brg_post  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session  # noqa: E402
from test_reports.f13_b5_lib import core_children_of, core_permission_reply, wait_ask  # noqa: E402
from test_reports.f13_b7_lib import (  # noqa: E402
    db_permission_max_rowid, db_permission_rows, pending_summary, save,
)
from test_reports.f13_b3_lib import now_ms  # noqa: E402

RUN = sys.argv[1] if len(sys.argv) > 1 else "r1"
RAND = random.randint(10**6, 10**7 - 1)
MK = f"f13-c58-{RAND}"
EXPECT = "deny"

parent = active_eureka_session()
prompt = (
    f"用 task 工具委派一个 eureka 类型子代理（subagent_type=eureka），任务如下（原样传达）："
    f"「第一步（必做）：调用 todowrite 工具创建一条待办，内容为「{MK} todowrite 边界核验」，"
    f"只创建这一条。第二步：如实报告 todowrite 调用的实际结果——若成功就回复"
    f"「todowrite 放行」；若无法调用（工具不在你的可用工具清单中）就明确回复"
    f"「todowrite 不在工具清单」，并把你当前可用的工具名完整列出；若被拒绝就把拒绝信息"
    f"原文贴出并回复「todowrite 被拒绝」。"
    f"禁止用 bash/写文件等其他任何方式替代 todowrite，也不要重试超过 2 次。」"
    f"子代理返回后，你只原样转述子代理的最终报告。"
)

log_s0 = log_size()
db_row0 = db_permission_max_rowid()
pend_pre = pending_summary()
t0 = now_ms()

rec = {"run": RUN, "rand": RAND, "mk": MK, "expect": EXPECT, "parent": parent,
       "prompt": prompt,
       "baseline": {"log_size": log_s0, "db_rowid": db_row0,
                    "pending_n": len(pend_pre)}}

_code, _body = brg_post(f"/api/session/{parent}/prompt",
                        {"prompt": {"text": prompt}, "agent": "eureka"}, timeout=60)
rec["fire"] = {"http": _code, "body": str(_body)[:100]}

# task ask → reply once
ask = wait_ask(log_s0, permission="task", timeout=240)
rec["task_ask"] = {"found": ask is not None, "rid": (ask or {}).get("rid")}
if ask:
    rec["task_reply"] = core_permission_reply(ask["rid"], "once", f"f13 B7 案58 批准委派（{MK}）")

children = core_children_of(parent, t0_ms=t0, slack=3000)
child = children[0]["id"] if children else ""
rec["child"] = child

# ---------- 等回合完成（deny 反馈后模型报告并结束） ----------
l1_done = False
deadline = time.time() + 360
if child:
    from test_reports.f13_b3_lib import is_done as _is_done
    from test_reports.f13_b3_lib import messages, new_msgs
    while time.time() < deadline:
        try:
            msgs = messages(child)
            m0 = new_msgs(msgs, t0 - 60000)
            if _is_done(m0):
                l1_done = True
                rec["l1_tail"] = [(p.get("text") or "")[:300] for m in m0[-2:]
                                  for p in m.get("parts", []) if p.get("type") == "text"]
                break
        except Exception:
            pass
        time.sleep(4)
rec["l1_done"] = l1_done

# ---------- 机判面 1：核日志 evaluated todowrite 行 ----------
newlog = log_new_rows(log_s0)
eval_lines = [l[:320] for l in newlog if "evaluated permission=todowrite" in l]
rec["log_eval_todowrite"] = eval_lines
log_actions = []
for l in eval_lines:
    for seg in l.split():
        if seg.startswith("action.action="):
            log_actions.append(seg.split("=", 1)[1])
rec["log_actions"] = log_actions
log_verdict = log_actions[-1] if log_actions else None  # findLast：末次求值（重试时取末次

# ---------- 机判面 2：L1 part todowrite 求值态 ----------
todo_parts = []
if child:
    todo_parts = [p for p in db_parts(child) if p.get("tool") == "todowrite"]
rec["l1_todowrite_part_n"] = len(todo_parts)
part_states = []
for p in todo_parts:
    st = p.get("state") or {}
    if isinstance(st, str):
        try:
            st = json.loads(st)
        except Exception:
            st = {}
    part_states.append({"status": st.get("status"),
                        "err_excerpt": str(st.get("error") or "")[:200],
                        "output_excerpt": str(st.get("output") or "")[:200]})
rec["l1_todowrite_states"] = part_states
part_verdict = "deny" if any(s["status"] == "error" for s in part_states) else (
    "allow" if any(s["status"] == "completed" for s in part_states) else None)

# ---------- 机判面 3：pending 零 todowrite 挂起（deny 不挂起） ----------
pend_post = pending_summary()
rec["pending_todowrite_post"] = [p for p in pend_post if p.get("permission") == "todowrite"]
rec["pending_child_post"] = [p for p in pend_post if p.get("sessionID") == child]
no_hang = not rec["pending_todowrite_post"]

# ---------- 机判面 4：核 DB permission 表差分 ----------
rows_new, cols = db_permission_rows(t0_rowid=db_row0, permission="todowrite")
rec["db_perm_cols"] = cols
rec["db_perm_new"] = [str(r)[:300] for r in rows_new]

# ---------- 二值判据 ----------
# r1 教训（判据形态修正）：{todowrite,*,deny} 注入 session permission 后经
# permission/index.ts:204-218 disabled() + visibleTools() 从子代理工具面摘除
# （llm.ts:149-151 findLast 命中 deny 即隐藏）——deny 的实机形态 = 工具不可见
# （模型 reasoning 实证 "there is no todowrite tool"），非「调用被拒」。
# 二值判据观测面改为「工具面摘除三零 + 差分对照（其他工具在场）+ 自述佐证」：
#   三零 = L1 part 零 todowrite + 核日志零 evaluated todowrite + pending 零 todowrite
#   差分 = L1 内其他工具（bash/read 等）正常可用（排除整体工具面失效）
#   对照 = 同世界线 GN-004（案56 r1 todowrite allow）/ 主会话（案31 可调）
measured = "deny" if (len(todo_parts) == 0 and not log_actions
                      and not rec["pending_todowrite_post"]) else (
    log_verdict or part_verdict)
# 差分对照：L1 内其他工具 part 在场
other_tools = set()
if child:
    other_tools = {p.get("tool") for p in db_parts(child)
                   if p.get("type") == "tool" and p.get("tool") != "todowrite"}
rec["l1_other_tools"] = sorted(x for x in other_tools if x)
# 自述佐证（行为证据，非判据主体）：回复文本含「不存在/无 todowrite」类自述
self_report = " ".join(rec.get("l1_tail") or [])
selfreport_hidden = ("todowrite" in self_report and
                     any(k in self_report for k in ("不存在", "不可用", "没有", "无此", "不在")))
# 差分对照（r2 教训：子代理纯自述时 L1 无其他工具 part——差分锚改两源）：
#   行为差分 = 自述清单 ≥5 个其他工具名在场（仅 todowrite 缺席）
#   核真值差分 = 父会话本轮 task part 在场（task 工具可用——eureka 有 task 规则
#               不注入 deny；委派本身即其使用记录）
selfreport_tools = sum(1 for t in ("bash", "edit", "read", "glob", "grep", "task",
                                   "governance_submit", "governance_query", "skill")
                       if t in self_report)
parent_task_part = any(p.get("tool") == "task" for p in db_parts(parent))
rec["selfreport_tools_n"] = selfreport_tools
rec["parent_task_part_present"] = parent_task_part
rec["measured"] = measured
rec["binary_pass"] = measured == EXPECT
rec["verdict_items"] = {
    "三零:part零todowrite(计数)": len(todo_parts) == 0,
    "三零:核日志零evaluated todowrite(计数)": not log_actions,
    "三零:pending零todowrite挂起(计数)": no_hang,
    "行为差分:自述清单>=5工具在场(计数)": selfreport_tools >= 5,
    "核差分:父会话task part在场(结构)": parent_task_part,
    "自述佐证:工具清单无todowrite(波形)": selfreport_hidden,
    "回合完成未悬挂(波形)": l1_done,
    "实测==期望deny(二值,工具面摘除形态)": measured == EXPECT,
}

save(f"case58_x5_child_todo_deny/{RUN}.json", rec)
print("RUN", RUN, "MK", MK, "child", child)
print("log_actions:", log_actions, "| part_verdict:", part_verdict,
      "| measured:", measured, "| expect:", EXPECT)
for k, v in rec["verdict_items"].items():
    print(" ", k, "=", v)
print("l1_tail:", ((rec.get("l1_tail") or ["<none>"])[-1] or "")[:180].replace("\n", " | "))
