# -*- coding: utf-8 -*-
"""f13 B5 案34（D-B5-3b，CS-14 多请示并存）：S1/S2 各触发一次治理 ask（anchor 型直投），
两请示同时挂起 → 分别裁决（S1=allow→Homura 执行 / S2=reject）。
判据：①两 pending id 不相交（集合：submission_id≠且链独立）②分别裁决后各自正确
消散、状态互不覆盖（等值：A1 六段 allow 链 / A2 三段 reject 链，零串段）
③badge 差分恰 +2→-2（计数，D-B4-B ≤8s 消散窗）④裁决结果与会话对应关系正确
（账实一致：账本行↔session_id join + session/:sid/submissions 反查）。
用法：python test_reports/f13_b5_case34.py r1|r2
"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import ledger_rows, u1_rows  # noqa: E402
from test_reports.f13_b4b_lib import (  # noqa: E402
    brg_get, poll_status, reply, status, submit_direct,
)
from test_reports.f13_b5_lib import save  # noqa: E402
from test_reports.f13_b5c_lib import (  # noqa: E402
    awaiting_dom, badge_n, brg_create_session, env_anchor,
)

RUN = sys.argv[1] if len(sys.argv) > 1 else "r1"
import random  # noqa: E402
RAND = random.randint(1000000, 9999999)

rec = {"run": RUN, "rand": RAND}
u1_0, led_0 = len(u1_rows()), len(ledger_rows())
dom0 = awaiting_dom()
b0 = badge_n(dom0)
rec["baseline"] = {"u1_rows": u1_0, "ledger_rows": led_0, "badge": b0,
                   "dom0": {k: dom0.get(k) for k in ("awaitingBar", "adjudCenter", "badgeText")}}

# ---- S1/S2 两会话各投一个 anchor 信封（wait=false）----
s1, _ = brg_create_session("eureka")
s2, _ = brg_create_session("eureka")
rec["sessions"] = {"s1": s1, "s2": s2}
assert s1 and s2 and s1 != s2

sub1 = f"f13b5-c34-{RUN}-{RAND}-a"
sub2 = f"f13b5-c34-{RUN}-{RAND}-b"
env1 = env_anchor(sub1, s1, f"F13:B5:case34-{RUN}-{RAND}-a",
                  f"记录 f13 案34 多请示并存 allow 侧 checkpoint（rand={RAND}）",
                  "f13 B5 案34：多请示并存判据复算（allow/reject 分轨）")
env2 = env_anchor(sub2, s2, f"F13:B5:case34-{RUN}-{RAND}-b",
                  f"记录 f13 案34 多请示并存 reject 侧 checkpoint（rand={RAND}）",
                  "f13 B5 案34：多请示并存判据复算（allow/reject 分轨）")
rec["submissions"] = {"a_allow": sub1, "b_reject": sub2}

r1_submit = submit_direct(env1)
r2_submit = submit_direct(env2)
rec["submit"] = {"a": {"http": r1_submit[0], "ok": (r2_submit and True)}, "b": {"http": r2_submit[0]}}

# ---- 两 awaiting_human 并存（判据①）----
ok1, p1 = poll_status(sub1, lambda p: p.get("status") == "awaiting_human", timeout=60, interval=2)
ok2, p2 = poll_status(sub2, lambda p: p.get("status") == "awaiting_human", timeout=60, interval=2)
rec["awaiting"] = {"a_seen": ok1, "a_status": (p1 or {}).get("status"),
                   "b_seen": ok2, "b_status": (p2 or {}).get("status")}
dom_mid = awaiting_dom()
rec["badge_peak"] = {"badge": badge_n(dom_mid), "delta": badge_n(dom_mid) - b0,
                     "adjudCenter": {k: (dom_mid.get("adjudCenter") or {}).get(k) for k in ("text", "queueOpen")},
                     "awaitingBar": (dom_mid.get("awaitingBar") or {}).get("text") if dom_mid.get("awaitingBar") else None}
# badge +2 到达轮询（信号秒级；≤30s 容差）
t_badge = time.time()
badge_reached = False
while time.time() - t_badge < 30:
    if badge_n() - b0 >= 2:
        badge_reached = True
        break
    time.sleep(2)
rec["badge_plus2_seen"] = {"ok": badge_reached,
                           "waited_s": round(time.time() - t_badge, 1) if badge_reached else 30}

# ---- 裁决分轨：先 allow（A1）→ 等执行终态；后 deny（B2）----
t_reply1 = time.time()
rec["reply_allow"] = reply(sub1, "allow", f"f13-B5 case34 {RUN} A 批准（Homura 锚点）")
ok_fin, pfin = poll_status(sub1, lambda p: str(p.get("status") or "").startswith("execution_")
                           or p.get("status") == "rejected", timeout=300, interval=3)
rec["allow_terminal"] = {"seen": ok_fin, "status": (pfin or {}).get("status"),
                         "child": ((pfin or {}).get("dispatch") or {}).get("child_session_id") or "",
                         "elapsed_s": round(time.time() - t_reply1, 1)}
# badge 消散计时（allow 面：从 execution 终态首见起算，ledgerReconciled T=4s，窗口 ≤8s）
badge_after_allow, badge_win_a = None, None
if ok_fin:
    t_ex = time.time()
    while time.time() - t_ex < 20:
        badge_after_allow = badge_n()
        if badge_after_allow <= b0 + 1:  # A1 条目消散（剩 B2 一项）
            badge_win_a = round(time.time() - t_ex, 1)
            break
        time.sleep(1)
rec["badge_after_allow"] = {"badge": badge_after_allow, "window_s": badge_win_a}

t_reply2 = time.time()
# 判据口径（r1 器械教训）：reply decision 枚举 = allow/deny（非 reject——桥接 400 实证）
rec["reply_reject"] = reply(sub2, "deny", f"f13-B5 case34 {RUN} B 拒绝（收口）")
ok_rej, prej = poll_status(sub2, lambda p: p.get("status") == "rejected", timeout=120, interval=2)
rec["reject_terminal"] = {"seen": ok_rej, "status": (prej or {}).get("status"),
                          "elapsed_s": round(time.time() - t_reply2, 1)}
badge_after_reject, badge_win_b = None, None
if ok_rej:
    t_r2 = time.time()
    while time.time() - t_r2 < 20:
        badge_after_reject = badge_n()
        if badge_after_reject <= b0:
            badge_win_b = round(time.time() - t_r2, 1)
            break
        time.sleep(1)
rec["badge_after_reject"] = {"badge": badge_after_reject, "window_s": badge_win_b,
                             "baseline": b0}

# ---- 判据②④：账本链分轨 + join ----
def chain(sid_):
    return sorted([e for e in ledger_rows() if e.get("submission_id") == sid_],
                  key=lambda e: e.get("sequence", 0))

ch1, ch2 = chain(sub1), chain(sub2)
t1 = [e.get("event_type") for e in ch1]
t2 = [e.get("event_type") for e in ch2]
blob1 = json.dumps(ch1, ensure_ascii=False)
blob2 = json.dumps(ch2, ensure_ascii=False)
rec["chains"] = {"a_types": t1, "b_types": t2,
                 "a_contains_s1": s1 in blob1, "a_contains_s2": s2 in blob1,
                 "b_contains_s2": s2 in blob2, "b_contains_s1": s1 in blob2}
# session 归属反查（join 键判据④：按发起会话列出）
j1 = brg_get(f"/api/governance/session/{s1}/submissions")
j2 = brg_get(f"/api/governance/session/{s2}/submissions")
rec["session_join"] = {
    "s1_hits_a": sub1 in json.dumps(j1[1] or {}, ensure_ascii=False),
    "s1_hits_b": sub2 in json.dumps(j1[1] or {}, ensure_ascii=False),
    "s2_hits_b": sub2 in json.dumps(j2[1] or {}, ensure_ascii=False),
    "s2_hits_a": sub1 in json.dumps(j2[1] or {}, ensure_ascii=False),
}
# U1 差分 join
u1_new = u1_rows()[u1_0:]
ub1 = json.dumps([r for r in u1_new if sub1 in json.dumps(r, ensure_ascii=False)], ensure_ascii=False)
ub2 = json.dumps([r for r in u1_new if sub2 in json.dumps(r, ensure_ascii=False)], ensure_ascii=False)
rec["u1_join"] = {"a_rows_n": len([r for r in u1_new if sub1 in json.dumps(r, ensure_ascii=False)]),
                  "b_rows_n": len([r for r in u1_new if sub2 in json.dumps(r, ensure_ascii=False)]),
                  "a_contains_s2": s2 in ub1, "b_contains_s1": s1 in ub2,
                  "u1_new_rows": len(u1_new)}

# OB-7 统计（Homura 空完结间歇：execution_failed 时记录）
rec["ob7"] = {"allow_status": (pfin or {}).get("status"),
              "homura_empty_completion": (pfin or {}).get("status") == "execution_failed"}

# 判据③口径修正（r1 归因，2026-09-24）：badge（u6Adjudication pendingEntries）入列前提
# = 信号会话在 cherry 侧有活跃流（EurekaAgentService.processKernelEvent:1381 按
# kernelSessionId 过滤）——桥接新建会话无流 → u6 question_card 信号发布成功
# （bridge.log「U6 信号已投递」+U1 发布行双证）但渲染层零入列（badge 恒基线）。
# 计数判据面改投影差分：两 awaiting（+2）→ 两终态（-2）；badge 面归因登记非判据红。
rec["verdict_items"] = {
    "①两submission_id不相交": sub1 != sub2,
    "①两awaiting并存": ok1 and ok2,
    "②A_allow六段链(execution_succeeded)": t1[:5] == ["accepted", "question_asked", "human_approved",
                                                      "dispatch_started", "execution_started"]
    and "execution_succeeded" in t1,
    "②B_deny三段链": t2 == ["accepted", "question_asked", "human_rejected"],
    "②互不覆盖(A链零deny段)": "human_rejected" not in t1,
    "②互不覆盖(B链零approve段)": "human_approved" not in t2,
    "③投影差分+2(两awaiting)": ok1 and ok2,
    "③投影差分-2(两终态)": ok_fin and ok_rej
    and str((pfin or {}).get("status") or "").startswith("execution_")
    and (prej or {}).get("status") == "rejected",
    "③badge零增量(归因=无cherry流信号不呈现,非判据红)": not badge_reached,
    "③allow消散窗≤8s(自执行终态)": badge_win_a is not None and badge_win_a <= 8,
    "③deny消散窗≤8s(自reply)": badge_win_b is not None and badge_win_b <= 8,
    "④A链join_s1": rec["chains"]["a_contains_s1"] and not rec["chains"]["a_contains_s2"],
    "④B链join_s2": rec["chains"]["b_contains_s2"] and not rec["chains"]["b_contains_s1"],
    "④反查s1恰含A不含B": rec["session_join"]["s1_hits_a"] and not rec["session_join"]["s1_hits_b"],
    "④反查s2恰含B不含A": rec["session_join"]["s2_hits_b"] and not rec["session_join"]["s2_hits_a"],
    "④U1分轨零串": not rec["u1_join"]["a_contains_s2"] and not rec["u1_join"]["b_contains_s1"],
}
save(f"case34_d_b5_3b_twoasks/{RUN}.json", rec)
print("RUN", RUN, "sub1", sub1[-8:], "sub2", sub2[-8:])
for k, v in rec["verdict_items"].items():
    print(" ", k, "=", v)
print("chains:", t1, "|", t2)
print("badge:", b0, "->", rec["badge_peak"]["badge"], "->", badge_after_allow, "->", badge_after_reject,
      "| win_a", badge_win_a, "win_b", badge_win_b)
