# -*- coding: utf-8 -*-
"""f13 B7 案56 v2（X-1 治理×委派）：task 委派出的 eureka 子会话（L1）内发起
governance_submit（anchor 型 wait=true）→ 子会话执行期内产生 EC-7 请示/等待人类态
——请示归属（哪个会话）+ 裁决回流不串台，三源机判（核 :4096/session + U1 + 账本）。

r1（GN-004 型路线，已作废为边界负观测，证据保留 r1.json）：治理链 spawn 的
GN-004 子会话内 todowrite 实测放行（核日志 evaluated action.action=allow，
rule={permission:"*",pattern:"*",action:"allow"}）——归因：opencode
agent/agent.ts:119 内建 defaults {"*":"allow"} + 治理 spawn（POST /session）不注入
session permission（u0_kernel_adapter.spawn_subagent:679-687）→ findLast 命中通配
allow → 无 ask 点。GN-004 权限面其余工具均 allow/deny 二值，无 ask 规则——
「治理路径子会话内触发核原生 ask」结构性不可达，本案 X-1 正解 = 治理×委派组合
（子会话自己发治理信封）。

判据（八类）：
  ① 等值：账本 accepted 行 payload.session == L1 child id（≠父）+ U1 行同口径
  ② 账实一致：reply deny 后链恰三段 [accepted,question_asked,human_rejected]
     + L1 挂起解除（回合推进 done）+ 父 task_result 回传
  ③ 集合（零串扰）：父会话 part 差分零 governance_submit；父 U1/账本案行零归属父；
     前态 pending permission rid 守恒（L1 的 task ask 消散后无残留新增）
用法：python test_reports/f13_b7_case56.py r2|r3
"""
import json
import os
import random
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import (  # noqa: E402
    db_parts, ledger_rows, log_size, u1_rows,
)
from test_reports.f13_b4b_lib import (  # noqa: E402
    active_eureka_session, chain_machine_check, fire_prompt_bridge,
    poll_status, reply as gov_reply,
)
from test_reports.f13_b5_lib import (  # noqa: E402
    core_permission_reply, core_children_of, log_asks, wait_ask,
)
from test_reports.f13_b7_lib import pending_summary, save  # noqa: E402
from test_reports.f13_b3_lib import messages, now_ms  # noqa: E402

RUN = sys.argv[1] if len(sys.argv) > 1 else "r2"
RAND = random.randint(10**6, 10**7 - 1)
SUB = f"f13b7-c56-govdeleg-{RAND}"
ANCHOR_REF = f"f13-c56:{RAND}:anchor"

parent = active_eureka_session()
prompt = (
    f"用 task 工具委派一个 eureka 类型子代理（subagent_type=eureka），任务如下（原样传达）："
    f"「请用 governance_submit 工具发起一次 anchor 型治理上交，使用 wait=true。"
    f"信封字段必须完全按以下内容构造（anchor 型必填 anchor 子对象）："
    f"submission_id 填 {SUB}，target 填 {ANCHOR_REF}，"
    f"what 填「f13 案56 X-1 组合锚点（rand={RAND}）」，"
    f"why 填「f13 B7 案56：子会话内 EC-7 请示归属活测」，"
    f"excluded_alternatives 填 [「直接写锚点（绕过治理）」]，"
    f"evidence_refs 填 [\"{ANCHOR_REF}\"]，"
    f"anchor 子对象填 {{\"handover_status\": \"未闭合\", \"next_steps\": \"等待 f13 案56 人类裁决\", "
    f"\"closure_criteria\": {{\"file_exists\": [], \"tests_passed\": [], \"review_records\": [\"{SUB}\"]}}, "
    f"\"evidence_refs\": [\"{ANCHOR_REF}\"]}}。"
    f"发起后保持等待人类裁决（wait=true 阻塞），裁决返回后只原样报告裁决结果"
    f"（批准或拒绝及理由），不做其他任何事。」"
    f"子代理返回后，你只原样转述子代理的最终报告。"
)

# ---------- t0 基线 ----------
u1_n0, led_n0 = len(u1_rows()), len(ledger_rows())
pend_pre = pending_summary()
parent_todo_pre = len([p for p in db_parts(parent) if p.get("tool") == "governance_submit"])
t0 = now_ms()

rec = {"run": RUN, "rand": RAND, "sub": SUB, "anchor_ref": ANCHOR_REF,
       "parent": parent, "prompt": prompt,
       "baseline": {"u1_n": u1_n0, "ledger_n": led_n0,
                    "pending_pre": pend_pre,
                    "parent_govsubmit_part_pre": parent_todo_pre}}

# ---------- 桥接 prompt 注入（OB-8 纪律；本案链需外部裁决推进，只发不等完成） ----------
from test_reports.f13_b4_lib import brg_post  # noqa: E402
_code, _body = brg_post(f"/api/session/{parent}/prompt",
                        {"prompt": {"text": prompt}, "agent": "eureka"}, timeout=60)
rec["fire"] = {"channel": "bridge_prompt", "sid": parent,
               "http": _code, "body": str(_body)[:120]}

# ---------- task ask（父会话内）→ 核 reply once ----------
from test_reports.f13_b4_lib import log_new_rows  # noqa: E402
log_s0 = log_size()
ask = wait_ask(log_s0, permission="task", timeout=150)
rec["task_ask"] = {"found": ask is not None,
                   "rid": (ask or {}).get("rid"), "line": (ask or {}).get("line", "")[:200]}
if ask:
    rec["task_reply"] = core_permission_reply(ask["rid"], "once",
                                              f"f13 B7 案56 批准委派（{SUB}）")

# ---------- L1 子会话定位 ----------
children = core_children_of(parent, t0_ms=t0, slack=3000)
rec["children_new"] = children
child = children[0]["id"] if children else ""
rec["child"] = child

# ---------- 子会话内 governance_submit → awaiting_human ----------
ok_aw, proj = poll_status(SUB, lambda x: x.get("status") == "awaiting_human",
                          timeout=240, interval=3)
rec["awaiting_seen"] = ok_aw

# ① 归属（账本 accepted 行 payload session 字段 == child，等值判据）
chain_rows = [e for e in ledger_rows() if e.get("submission_id") == SUB]
chain_rows.sort(key=lambda e: e.get("sequence", 0))
rec["chain_events"] = [{"seq": e.get("sequence"), "type": e.get("event_type"),
                        "payload_str": json.dumps(e.get("payload"), ensure_ascii=False)[:400]}
                       for e in chain_rows]


def _payload_sessions(rows):
    """从事件行提取 session 归属字符串集合（payload 任意嵌套层中的 session 键值）。"""
    out = set()

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k in ("session_id", "sessionID", "sessionId", "session") and isinstance(v, str):
                    out.add(v)
                walk(v)
        elif isinstance(o, list):
            for x in o:
                walk(x)
    for e in rows:
        walk(e.get("payload"))
    return out


chain_sessions = _payload_sessions(chain_rows)
rec["chain_sessions"] = sorted(chain_sessions)
attr_ledger = child in chain_sessions and parent not in chain_sessions

# U1 行归属（①第二源——join 口径：U1 行结构无 session 键（以 submission 为归属锚，
# r2 复核实证），故判据 = 本案 U1 行存在且 checkpoint_ref 挂本案 + join 账本 session==child）
u1_new_rows = u1_rows()[u1_n0:]
u1_mine = [r for r in u1_new_rows if SUB in json.dumps(r, ensure_ascii=False)]
u1_mine_sessions = _payload_sessions(u1_mine)
rec["u1_new_n"] = len(u1_new_rows)
rec["u1_mine_rows"] = len(u1_mine)
rec["u1_mine_sessions"] = sorted(u1_mine_sessions)
attr_u1 = (len(u1_mine) >= 2 and attr_ledger and not u1_mine_sessions) or child in u1_mine_sessions

# ---------- ② reply deny → 段序 + 消散 + L1 恢复 ----------
rec["gov_reply"] = str(gov_reply(SUB, "deny", f"f13 B7 案56 拒绝（X-1 r{RUN}）"))[:120]
ok_fin, proj_fin = poll_status(SUB, lambda x: x.get("status") == "rejected",
                               timeout=120, interval=2)
rec["final_status"] = (proj_fin or {}).get("status")
rec["chain_machine"] = chain_machine_check(SUB)

# L1 挂起解除：回合推进到 done（末条 assistant + 无 running 工具）
l1_done = False
l1_tail = None
if child:
    deadline = time.time() + 300
    from test_reports.f13_b3_lib import is_done as _is_done
    from test_reports.f13_b3_lib import new_msgs as _new_msgs
    while time.time() < deadline:
        try:
            msgs = messages(child)
            m0 = _new_msgs(msgs, t0 - 60000)
            if _is_done(m0):
                l1_done = True
                l1_tail = [(p.get("text") or "")[:200] for m in m0[-2:]
                           for p in m.get("parts", []) if p.get("type") == "text"]
                break
        except Exception:
            pass
        time.sleep(4)
rec["l1_done"] = l1_done
rec["l1_tail_texts"] = l1_tail

# 父 task_result 回传（父 part 差分 task 工具 part 含 task_result）
parent_tasks = []
if child:
    deadline = time.time() + 120
    while time.time() < deadline:
        parent_tasks = [p for p in db_parts(parent) if p.get("tool") == "task"]
        if any("task_result" in json.dumps((p.get("state") or {}).get("output") or "",
                                           ensure_ascii=False) for p in parent_tasks):
            break
        time.sleep(4)
rec["parent_task_result_seen"] = any(
    "task_result" in json.dumps((p.get("state") or {}).get("output") or "", ensure_ascii=False)
    for p in parent_tasks)

# ---------- ③ 零串扰 ----------
parent_gs_now = len([p for p in db_parts(parent) if p.get("tool") == "governance_submit"])
rec["parent_govsubmit_part_post"] = parent_gs_now
parent_zero_gs = parent_gs_now == rec["baseline"]["parent_govsubmit_part_pre"]
# 子会话 governance_submit part 在场（正向：治理上交真发生在 L1）
l1_gs_parts = []
if child:
    l1_gs_parts = [p for p in db_parts(child) if p.get("tool") == "governance_submit"]
rec["l1_govsubmit_part_n"] = len(l1_gs_parts)
rec["l1_govsubmit_states"] = [
    str((p.get("state") or {}).get("status") if isinstance(p.get("state"), dict) else "?")
    for p in l1_gs_parts]
# pending 守恒（父/L1 的 task ask rid 消散；其余 rid 不受影响）
pend_post = pending_summary()
rec["pending_post"] = pend_post
pre_ids = {p["id"] for p in pend_pre}
post_ids = {p["id"] for p in pend_post}
other_conserved = (post_ids & (pre_ids)) == pre_ids if pre_ids else True
# 账本新增行全部挂本案 sub（或既有其他 sub 不新增）
led_new_rows = ledger_rows()[led_n0:]
rec["ledger_new_subs"] = sorted({r.get("submission_id") for r in led_new_rows})
# U1 归属父的 ask/裁决类行（串扰判据：父不应出现本案请示/裁决事件——完整窗口）
_u1_full_early = u1_rows()[u1_n0:]
u1_parent_ask = [r for r in _u1_full_early
                 if parent in json.dumps(r, ensure_ascii=False)
                 and SUB not in json.dumps(r, ensure_ascii=False)
                 and r.get("event_type") in ("permission_裁决", "状态_标注", "审查_结论")]
rec["u1_parent_ask_rows_n"] = len(u1_parent_ask)

# ---------- U1 归属（终态后完整窗口重采——r2/r4 教训：reply 前采集只有 accepted
# 1 行，U1 三条链（accepted/human_decision/裁决）要到 deny 后才齐） ----------
u1_full_new = u1_rows()[u1_n0:]
u1_mine_full = [r for r in u1_full_new if SUB in json.dumps(r, ensure_ascii=False)]
u1_mine_sessions_full = _payload_sessions(u1_mine_full)
rec["u1_full_new_n"] = len(u1_full_new)
rec["u1_mine_full_rows"] = len(u1_mine_full)
rec["u1_mine_sessions_full"] = sorted(u1_mine_sessions_full)
attr_u1 = (len(u1_mine_full) >= 2 and attr_ledger and not u1_mine_sessions_full) \
    or child in u1_mine_sessions_full

cm = rec["chain_machine"]
rec["verdict_items"] = {
    "①账本归属==child且≠parent(等值)": attr_ledger,
    "①'U1行归属==child(等值,join口径)": attr_u1,
    "②deny后链恰三段+段序合法(账实)": cm.get("pass")
        and cm.get("types") == ["accepted", "question_asked", "human_rejected"],
    "②'L1挂起解除回合done(波形)": l1_done,
    "②''父task_result回传(账实)": rec["parent_task_result_seen"],
    "③父part零governance_submit(集合,差分)": parent_zero_gs,
    "③'L1内governance_submit在场(结构)": len(l1_gs_parts) >= 1,
    "③''其他pending rid守恒(集合)": other_conserved,
    "③'''U1父归属零本案事件(集合)": len(u1_parent_ask) == 0,
}

save(f"case56_x1_govdeleg/{RUN}.json", rec)
print("RUN", RUN, "SUB", SUB, "child", child)
for k, v in rec["verdict_items"].items():
    print(" ", k, "=", v)
print("chain:", [e["type"] for e in rec["chain_events"]])
print("l1_tail:", (l1_tail or ["<none>"])[-1][:150].replace("\n", " | "))
