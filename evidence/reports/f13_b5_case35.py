# -*- coding: utf-8 -*-
"""f13 B5 案35（D-B5-3c，CS-14 多子会话委派 + f8①④ 并行不膨胀承证）：
同一父会话单回合连续两次 task 委派（不同 eureka 子代理实例）。
形态注记：background 实验旗标实测关（GET /experimental/capabilities →
backgroundSubagents=false，2026-09-24）→ foreground 串行形态（第二个委派
在第一个 task_result 返回后发起；真时间窗重叠并发在 foreground 语义下结构性
不可能——task 工具阻塞父回合）。并发性承证归案33（多会话面）。
判据：①两子会话独立完整（等值：各自 marker 命中）②委派区/Sessions/Dexie/
agents.db 增量恰 2 无重复条目（计数：核 children 恰 2 + UI 面增量恰 2 无膨胀——
f8①④「并行不膨胀」承证；D1 终态口径：task 路径子会话应登记且委派区有呈现，
F6-γ/F5 随 D1 归零）③父会话两个
task_result 各自正确（等值：两 task part output 各含各 marker）。
用法：python test_reports/f13_b5_case35.py r1|r2
"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import messages, now_ms, wait_done  # noqa: E402
from test_reports.f13_b4_lib import brg_post, ledger_rows, log_size, u1_rows  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session  # noqa: E402
from test_reports.f13_b5_lib import (  # noqa: E402
    core_children_of, core_permission_reply, db_counts, deleg_count_dom,
    deleg_zone_dom, log_asks, save, subagent_block_dom, task_parts, wait_ask,
)
from test_reports.f13_b5c_lib import dexie_sub_count  # noqa: E402

RUN = sys.argv[1] if len(sys.argv) > 1 else "r1"
import random  # noqa: E402
MK1 = f"f13-c35-{RUN}-sub1-mk"
MK2 = f"f13-c35-{RUN}-sub2-mk"
PROMPT = (
    f"请依次做两件事，每件事都完成后才做下一件："
    f"第一件：用 task 工具委派一个 eureka 类型子代理（任务描述写「回显一」），"
    f"子代理任务：只回复这一行文本：{MK1}。"
    f"第二件：再用 task 工具委派另一个 eureka 类型子代理（任务描述写「回显二」），"
    f"子代理任务：只回复这一行文本：{MK2}。"
    f"最后只回复：两件委派均已完成。"
)

rec = {"run": RUN, "mk1": MK1, "mk2": MK2, "prompt": PROMPT,
       "form": "foreground 串行（background 旗标关：capabilities backgroundSubagents=false）"}
u1_0, led_0 = len(u1_rows()), len(ledger_rows())
rec["baseline"] = {"u1_rows": u1_0, "ledger_rows": led_0, "log_size": log_size(),
                   "dexie": dexie_sub_count(), "db": db_counts()}

sid = active_eureka_session()
rec["parent_sid"] = sid
assert sid, "无活跃 eureka 会话"

t0 = now_ms()
log0 = rec["baseline"]["log_size"]
code, body = brg_post(f"/api/session/{sid}/prompt",
                      {"prompt": {"text": PROMPT}, "agent": "eureka"}, timeout=60)
rec["inject"] = {"http": code, "t0": t0}

# 两 ask 依次裁决（rid 去重 + 基线滚动，案29 工艺）
handled, asks = set(), []
cur_base = log0
deadline = time.time() + 600
while len(asks) < 2 and time.time() < deadline:
    ask = wait_ask(cur_base, "task", timeout=max(60, int(deadline - time.time())), interval=2)
    if not ask:
        break
    if ask["rid"] in handled:
        cur_base = log_size()
        continue
    handled.add(ask["rid"])
    rc, _rb = core_permission_reply(ask["rid"], "once", f"f13-B5 case35 {RUN} L{len(asks)+1} 批准")
    asks.append({"rid": ask["rid"], "layer": len(asks) + 1, "reply_http": rc})
    cur_base = log_size()
rec["asks"] = asks

msgs, done, _snaps = wait_done(sid, t0, timeout=480)
rec["parent_done"] = done

# 判据①：两子会话独立完整
kids = core_children_of(sid, t0)
rec["children"] = kids
kid_marks = {}
for k in kids:
    try:
        blob = " ".join((p.get("text") or "") for m in messages(k["id"]) for p in m.get("parts", [])
                        if p.get("type") == "text")
        kid_marks[k["id"]] = {"mk1": MK1 in blob, "mk2": MK2 in blob}
    except Exception as e:
        kid_marks[k["id"]] = {"err": str(e)[:80]}
rec["kid_marks"] = kid_marks

# 判据③：父 task parts（t0 时窗差分——父会话跨轮复用，全史含历史轮 part，r2 器械修正）
tp_all_hist = task_parts(sid)
from test_reports.f13_b4_lib import db_parts as _db_parts  # noqa: E402
_raw = [p for p in _db_parts(sid, like="task") if p.get("type") == "tool" and p.get("tool") == "task"]
_win = []
for p in _raw:
    tc = ((p.get("time") or {}).get("created")) or 0
    if tc >= t0 - 2500:
        _win.append(p)
rec["task_parts_window_n"] = {"hist_total": len(tp_all_hist), "in_window": len(_win)}
tp = []
for p in _win:
    st = p.get("state") or {}
    if isinstance(st, str):
        try:
            st = json.loads(st)
        except Exception:
            st = {}
    outp = st.get("output")
    if isinstance(outp, str):
        try:
            outp = json.loads(outp)
        except Exception:
            pass
    inp = st.get("input")
    if isinstance(inp, str):
        try:
            inp = json.loads(inp)
        except Exception:
            pass
    tp.append({"status": st.get("status"), "input_desc": (inp or {}).get("description"),
               "output": outp if not isinstance(outp, str) else outp})
rec["task_parts"] = [
    {"status": p.get("status"), "input_desc": p.get("input_desc"),
     "output_tail": str(p.get("output"))[-200:]} for p in tp[-3:]]
out_blob1 = str(tp[0].get("output")) if len(tp) > 0 else ""
out_blob2 = str(tp[1].get("output")) if len(tp) > 1 else ""

# 判据②：增量恰 2（核）+ UI 面零膨胀（f8①④）
rec["after"] = {"dexie": dexie_sub_count(), "db": db_counts(),
                "subagent_block": subagent_block_dom(), "deleg_count": deleg_count_dom(),
                "zone": deleg_zone_dom()}
dex0 = rec["baseline"]["dexie"]
dex1 = rec["after"]["dexie"]
dex_delta = {k: (dex1.get(k) or 0) - (v or 0) for k, v in dex0.items() if k in dex1} if isinstance(dex0, dict) else {}
rec["verdict_items"] = {
    "①子会话恰2": len(kids) == 2,
    "①子会话均eureka": all(k.get("agent") == "eureka" for k in kids),
    "①子1含MK1": any(v.get("mk1") for v in kid_marks.values()),
    "①子2含MK2": any(v.get("mk2") for v in kid_marks.values()),
    "①两marker各自归属互斥": sum(1 for v in kid_marks.values() if v.get("mk1") and v.get("mk2")) == 0,
    "②核children恰2无重复": len(kids) == 2 and len({k["id"] for k in kids}) == 2,
    # D1 重判（2026-09-25，变更档 模块0-20260925-02）：懒登记口径已否决，终态口径=核有的 cherry 也应有
    # ②两项预期由 0 翻转为 2：task 子会话应有登记行（agents.db）且委派区有呈现（Dexie）
    "②Dexie块增量(预期=2,D1后F5归零)": (sum(dex_delta.values()) == 2) if dex_delta else None,
    "②agents.db父链增量(预期=2,D1核镜像)": ((rec["after"]["db"].get("with_parent") or 0)
    - (rec["baseline"]["db"].get("with_parent") or 0)) == 2,
    "③父task_part恰2": len(tp) == 2,
    "③task1含MK1": MK1 in out_blob1,
    "③task2含MK2": MK2 in out_blob2,
    "两ask全200": all(a["reply_http"] == 200 for a in asks) if asks else False,
    "parent_done": done,
}
save(f"case35_d_b5_3c_twotasks/{RUN}.json", rec)
print("RUN", RUN, "parent", sid[-10:])
for k, v in rec["verdict_items"].items():
    print(" ", k, "=", v)
print("kids:", [(k["id"][-10:], k["agent"], kid_marks.get(k["id"], {}).get("mk1"), kid_marks.get(k["id"], {}).get("mk2")) for k in kids])
print("asks:", len(asks), "dex_delta:", dex_delta)
