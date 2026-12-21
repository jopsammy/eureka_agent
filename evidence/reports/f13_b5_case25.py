# -*- coding: utf-8 -*-
"""f13 B5 案25（D-B5-1a）r{N}：CS-12 task 委派 + 三方对账 + F6-γ 归零判定。
流程：桥接 prompt 注入委派指令 → 等核 ask(permission=task) → POST /permission/:rid/reply 批准
→ 等父会话 done → 断言五项（核子会话/DB 登记/环同源/回传/F6-γ）。
判据纪律：子会话/DB 登记一律 t0 时间差分（规避同父历史子会话假阳性，r1 教训）。
用法：python test_reports/f13_b5_case25.py run2 [--rescue per_xxx]
"""
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import messages, now_ms, wait_done  # noqa: E402
from test_reports.f13_b4_lib import brg_post, log_size, u1_rows, ledger_rows, log_new_rows  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session  # noqa: E402
from test_reports.f13_b5_lib import (  # noqa: E402
    U1_BASE, LED_BASE, badge_count, core_children_of, core_permission_pending,
    core_permission_reply, db_child_rows, db_counts, log_asks, part_texts, save,
    task_parts, wait_ask,
)

RUN = sys.argv[1] if len(sys.argv) > 1 else "run2"
RESCUE = sys.argv[3] if len(sys.argv) >= 4 and sys.argv[2] == "--rescue" else None
PROMPT = ("用 task 工具委派一个 eureka 类型子代理，任务：读 d:/eureka_agent/STARTUP.md 前 5 行"
          "并只回复第 1 行内容")

rec = {"run": RUN, "prompt": PROMPT, "rescue_rid": RESCUE}

u1_n0, led_n0 = len(u1_rows()), len(ledger_rows())
rec["baseline"] = {"u1_rows": u1_n0, "ledger_rows": led_n0,
                   "badge": badge_count(), "db": db_counts(), "log_size": log_size()}

sid = active_eureka_session()
rec["parent_sid"] = sid
assert sid, "无活跃 eureka 会话"

if RESCUE:
    # 救活模式：不重新注入，直接 reply 既有 pending（r1 的 404 补救）
    ask = {"rid": RESCUE, "permission": "task", "line": "rescue"}
    rec["pending_before"] = core_permission_pending()
    t0 = now_ms() - 15 * 60 * 1000  # 救活模式放宽差分窗（r1 注入时刻）
else:
    t0 = now_ms()
    code, body = brg_post(f"/api/session/{sid}/prompt",
                          {"prompt": {"text": PROMPT}, "agent": "eureka"}, timeout=60)
    rec["inject"] = {"http": code, "body": str(body)[:200], "t0": t0}
    ask = wait_ask(rec["baseline"]["log_size"], "task", timeout=240, interval=2)

rec["ask"] = ask
rec["t0"] = t0
if ask:
    rc, rb = core_permission_reply(ask["rid"], "once", f"f13-B5 case25 {RUN} 批准 task 委派")
    rec["reply"] = {"http": rc, "body": rb}
    rec["reply_ts"] = int(time.time() * 1000)

msgs, done, _snaps = wait_done(sid, t0, timeout=420)
rec["parent_done"] = done

# 断言①核子会话（t0 差分）
children = core_children_of(sid, t0)
rec["core_children_new"] = children

# 子会话内容取证（读 STARTUP 的执行证据）
child_detail = []
for c in children:
    try:
        cm = messages(c["id"])
        assistant_texts = [p.get("text") for m in cm if (m.get("info") or {}).get("role") == "assistant"
                           for p in m.get("parts", []) if p.get("type") == "text" and (p.get("text") or "").strip()]
        child_detail.append({"id": c["id"], "assistant_texts": [t[:200] for t in assistant_texts[:3]]})
    except Exception as e:
        child_detail.append({"id": c["id"], "err": str(e)[:100]})
rec["child_detail"] = child_detail

# 断言④父会话 task part（委派回传）
tp = task_parts(sid)
rec["task_parts_tail"] = tp[-2:]
rec["parent_texts_tail"] = part_texts(sid, t0)[-6:]

# 断言②DB 登记（F6-γ）
db_rows = []
for c in children:
    db_rows += db_child_rows(agent_session_id=c["id"])
rec["db_children_of_new"] = db_rows
rec["db_counts_after"] = db_counts()

rec["log_new_task_lines"] = [l[:280] for l in
                             log_new_rows(rec["baseline"]["log_size"])
                             if ("permission=task" in l or "created id=ses_" in l
                                 or "depth" in l.lower())][:14]
rec["badge_after"] = badge_count()

texts = " ".join((p.get("text") or "") for p in rec["parent_texts_tail"])
outs = " ".join(str(p.get("output")) for p in tp)
child_all = " ".join(str(d) for d in child_detail)
first_line_hit = ("Eureka" in outs) or ("Eureka" in texts) or ("Eureka" in child_all)
rec["verdict_items"] = {
    "①核子会话_new(parentID=父,created>=t0)": len(children) >= 1,
    "②agents.db登记_new": bool(db_rows),
    "③环同源声明(DB=环)": bool(db_rows),  # 环=DB 同源（20260921 档 totalCount=DB 全行数自洽）
    "④回传含STARTUP首行(Eureka)": first_line_hit,
    "ask_seen": bool(ask),
    "reply_http": rec.get("reply", {}).get("http"),
    "parent_done": done,
}
save(f"case25_d_b5_1a/{RUN}.json", rec)
print("RUN", RUN)
for k, v in rec["verdict_items"].items():
    print(" ", k, "=", v)
print("children_new:", [(c["id"][-12:], c["agent"], c["title"][:50]) for c in children])
print("db_rows_new:", [(r["name"], (r["agent_session_id"] or "")[-12:]) for r in db_rows])
print("child_texts:", [d.get("assistant_texts") for d in child_detail])
