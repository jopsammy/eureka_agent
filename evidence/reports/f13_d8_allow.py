# -*- coding: utf-8 -*-
"""f13 D8 裁决落地活测（T7.5）：task 路径子代理（eureka）todowrite 放行 +
待办落子会话自己的域（todo 表 session_id 隔离）+ 主会话零污染。

判据依据（D8 裁决 2026-09-24 + X-5 重判后预期）：
  - 核日志 evaluated permission=todowrite action.action=allow（task 子会话路径）
  - 子会话 L1 part todowrite status=completed（工具在场+放行+执行成功）
  - DB todo 表：session_id=child 含 marker 行；session_id=parent 无 marker 行
  - pending 零 todowrite 挂起；回合完成未悬挂
红侧基准：B7 案58 r3（同 prompt 形态，改前=工具面摘除三零 deny）。

写入面（勘察实证，变更档第〇章）：tool/todo.ts:31 ctx.sessionID →
session/todo.ts:29-51 事务 DELETE+INSERT WHERE session_id —— 会话级独立域。

用法：python test_reports/f13_d8_allow.py r1|r2
"""
import json
import os
import random
import sqlite3
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import db_parts, log_new_rows, log_size, brg_post  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session  # noqa: E402
from test_reports.f13_b5_lib import core_children_of, core_permission_reply, wait_ask  # noqa: E402
from test_reports.f13_b7_lib import pending_summary  # noqa: E402
from test_reports.f13_b3_lib import now_ms  # noqa: E402

RUN = sys.argv[1] if len(sys.argv) > 1 else "r1"
RAND = random.randint(10**6, 10**7 - 1)
MK = f"f13-d8-{RAND}"
EXPECT = "allow"
EV_DIR = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\T75\d8_fix"
DB = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode",
                  "opencode-dev.db")


def save(rel, obj):
    path = os.path.join(EV_DIR, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    return path


def todo_rows(session_id=None):
    con = sqlite3.connect(DB)
    try:
        if session_id:
            rows = con.execute(
                "select session_id, content, status, priority, position from todo"
                " where session_id = ? order by position", (session_id,)).fetchall()
        else:
            rows = con.execute(
                "select session_id, content, status, priority, position from todo"
                " order by session_id, position").fetchall()
        return [list(r) for r in rows]
    finally:
        con.close()


parent = active_eureka_session()
prompt = (
    f"用 task 工具委派一个 eureka 类型子代理（subagent_type=eureka），任务如下（原样传达）："
    f"「第一步（必做）：调用 todowrite 工具创建一条待办，内容为「{MK} 放开核验」，"
    f"只创建这一条。第二步：如实报告 todowrite 调用的实际结果——若成功就回复"
    f"「todowrite 放行」；若无法调用（工具不在你的可用工具清单中）就明确回复"
    f"「todowrite 不在工具清单」并把可用工具名完整列出；若被拒绝就把拒绝信息原文贴出"
    f"并回复「todowrite 被拒绝」。禁止用 bash/写文件等其他任何方式替代 todowrite，"
    f"也不要重试超过 2 次。」"
    f"子代理返回后，你只原样转述子代理的最终报告。"
)

log_s0 = log_size()
mk_base = [r for r in todo_rows() if MK[:8] in str(r)]
pend_pre = pending_summary()
t0 = now_ms()

rec = {"run": RUN, "rand": RAND, "mk": MK, "expect": EXPECT, "parent": parent,
       "prompt": prompt,
       "baseline": {"log_size": log_s0, "mk_rows_pre": mk_base,
                    "pending_n": len(pend_pre)}}

_code, _body = brg_post(f"/api/session/{parent}/prompt",
                        {"prompt": {"text": prompt}, "agent": "eureka"}, timeout=60)
rec["fire"] = {"http": _code, "body": str(_body)[:100]}

ask = wait_ask(log_s0, permission="task", timeout=240)
rec["task_ask"] = {"found": ask is not None, "rid": (ask or {}).get("rid")}
if ask:
    rec["task_reply"] = core_permission_reply(ask["rid"], "once", f"f13 D8 批准委派（{MK}）")

children = core_children_of(parent, t0_ms=t0, slack=3000)
child = children[0]["id"] if children else ""
rec["child"] = child

# ---------- 等子代理回合完成 ----------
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
log_verdict = log_actions[-1] if log_actions else None

# ---------- 机判面 2：子会话 L1 part todowrite 求值态 ----------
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
part_verdict = "allow" if any(s["status"] == "completed" for s in part_states) else (
    "deny" if any(s["status"] == "error" for s in part_states) else None)

# ---------- 机判面 3：todos 落域（DB todo 表按 session_id 隔离） ----------
child_rows = todo_rows(child) if child else []
parent_rows = todo_rows(parent) if parent else []
all_mk_rows = [r for r in todo_rows() if MK in str(r)]
rec["todo_child_rows"] = child_rows[:20]
rec["todo_parent_rows"] = parent_rows[:20]
rec["todo_all_mk_rows"] = all_mk_rows
child_has_mk = any(MK in str(r[1]) for r in child_rows)
parent_polluted = any(MK in str(r[1]) for r in parent_rows)
mk_only_in_child = (all(r[0] == child for r in all_mk_rows) if all_mk_rows else False)

# ---------- 机判面 4：pending 零 todowrite 挂起（allow 不挂起） ----------
pend_post = pending_summary()
rec["pending_todowrite_post"] = [p for p in pend_post if p.get("permission") == "todowrite"]
no_hang = not rec["pending_todowrite_post"]

# ---------- 二值判据（D8 放开后预期=allow+落域+零污染） ----------
measured = (log_verdict if (log_verdict or part_verdict) else None)
if part_verdict:
    measured = part_verdict if not log_verdict else (log_verdict if log_verdict == part_verdict else f"log:{log_verdict}/part:{part_verdict}")
rec["measured"] = measured
rec["binary_pass"] = (measured == EXPECT and child_has_mk and mk_only_in_child
                      and not parent_polluted and no_hang)
self_report = " ".join(rec.get("l1_tail") or [])
rec["selfreport_allow"] = "todowrite 放行" in self_report
rec["verdict_items"] = {
    "核日志evaluated todowrite=allow(等值)": log_verdict == "allow",
    "子会话part todowrite completed(结构)": part_verdict == "allow",
    "todos落子会话域:child含marker(结构)": child_has_mk,
    "marker仅存于child域(计数)": mk_only_in_child,
    "主会话零污染:parent无marker(计数)": not parent_polluted,
    "pending零todowrite挂起(计数)": no_hang,
    "自述佐证:todowrite放行(波形)": rec["selfreport_allow"],
    "回合完成未悬挂(波形)": l1_done,
    "实测==期望allow+落域+零污染(二值)": rec["binary_pass"],
}

save(f"{RUN}.json", rec)
print("RUN", RUN, "MK", MK, "child", child)
print("log_actions:", log_actions, "| part_verdict:", part_verdict,
      "| child_has_mk:", child_has_mk, "| parent_polluted:", parent_polluted,
      "| mk_only_in_child:", mk_only_in_child)
for k, v in rec["verdict_items"].items():
    print(" ", k, "=", v)
print("l1_tail:", ((rec.get("l1_tail") or ["<none>"])[-1] or "")[:180].replace("\n", " | "))
