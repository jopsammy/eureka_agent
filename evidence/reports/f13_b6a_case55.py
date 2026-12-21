# -*- coding: utf-8 -*-
"""f13 B6A 案55 · D-B5-2 复验（awaiting 状态条 reload 不重建——D-B6-E/F 修复后）。

触发 ask 挂起（wait=true 直投 anchor 信封，挂 UI active 会话——OB-9 纪律）→
awaiting 状态条在场确认 → v3 reload → +10s/+30s 复采：
  预期判读：u6Signal.awaitingHuman 桶独立于 gate 桶（D-B6-E/F 修复的 poll/push
  链不覆盖 awaiting 桶）→ 状态条仍不重建 → 三值「未闭合（红）」维持登记
  （归 C3 呈报，不修——u6Signal 桶持久化属产品语义）；若已自愈则按实际出三值。
收口：reply deny → badge/bar 消散链正常性（对照面）。
证据 → evidence/B6/case55_awaiting_reload/
复算：python test_reports/f13_b6a_case55.py
"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b4b_lib import active_eureka_session, poll_status, reply  # noqa: E402
from test_reports.f13_b5c_lib import (  # noqa: E402
    awaiting_dom, env_anchor, submit_wait_bg, u6store, v3_reload, wait_dom_pred)
from test_reports.f13_b6_lib import save  # noqa: E402

sub = f"f13b6a-c55-await-{int(time.time()) % 10000000}"

rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "case": "case55_awaiting_reload", "sub": sub}
sid = active_eureka_session()
rec["sid"] = sid

# 收口 r1 遗留（无 wait 轮的事务——若仍 awaiting）
try:
    from test_reports.f13_b4b_lib import status as _st
    prev = _st("f13b6a-c55-await-206731")
    if (prev or {}).get("status") not in ("rejected", "execution_succeeded", "execution_failed"):
        reply("f13b6a-c55-await-206731", "deny", "f13 B6A 案55 r1 无效轮收口")
    rec["r1_closeout_status"] = (prev or {}).get("status")
except Exception as e:
    rec["r1_closeout_status"] = f"ERR {str(e)[:80]}"

# ---- 触发 ask 挂起（wait=true 直投——信封顶层 wait 字段，r1 教训：无 wait 则
# 端点不阻塞、P2a enter 信号不发布、bar 恒缺）----
env = env_anchor(sub, sid, "f13-b6a-c55-await", "案55 D-B5-2 复验：awaiting 状态条 reload 重建性",
                 "B6 案组 α：D-B6-E/F 修复后 awaitingHuman 桶恢复源复验")
env["evidence_refs"] = ["evidence/B6/case55_awaiting_reload/r2.json"]
env["wait"] = True
box = submit_wait_bg(env)
ok_await, dom_pre = wait_dom_pred(lambda d: bool(d.get("awaitingBar")), timeout=45, interval=2)
rec["await_seen"] = ok_await
rec["dom_pre_reload"] = dom_pre
rec["store_pre_reload"] = u6store()

if not ok_await:
    rec["verdict_overall"] = "无效轮（awaiting 条未出现——见 dom_pre_reload/wait 语义）"
    path = save("case55_awaiting_reload/r2.json", rec)
    print(json.dumps(rec, ensure_ascii=False, indent=1)[:1800])
    print("saved:", path)
    sys.exit(0)

# ---- v3 reload → 复采 ----
rec["reload"] = v3_reload(settle_s=8)
time.sleep(10)
rec["dom_plus10"] = awaiting_dom()
rec["store_plus10"] = u6store()
time.sleep(20)
rec["dom_plus30"] = awaiting_dom()
rec["store_plus30"] = u6store()

bar_after = bool((rec["dom_plus30"] or {}).get("awaitingBar"))
store_after = (rec["store_plus30"] or {}).get("awaitingHuman")
badge_after = (rec["store_plus30"] or {}).get("adjPending")

# ---- 收口：reply deny ----
rec["reply"] = str(reply(sub, "deny", "f13 B6A 案55 复验收口 deny"))[:120]
ok_rej, proj = poll_status(sub, lambda p: p.get("status") == "rejected", timeout=90, interval=2)
rec["rejected_seen"] = ok_rej
time.sleep(6)
rec["dom_after_reply"] = awaiting_dom()
rec["store_after_reply"] = u6store()

# ---- 三值判读 ----
rec["judgement"] = {
    "bar_rebuilt_after_reload": bar_after,
    "awaitingHuman_store_after_reload": store_after,
    "badge_pending_recovered": (badge_after or 0) >= 1,
    "reply_close_ok": ok_rej,
    "verdict": ("未闭合（红）——维持 D-B5-2 登记（归 C3 呈报，不修）"
                if not bar_after else
                "已闭合（D-B6-E/F 修复连带覆盖 awaiting 桶——按实际改判）"),
}
rec["verdict_overall"] = rec["judgement"]["verdict"]
path = save("case55_awaiting_reload/r2.json", rec)
print(json.dumps({k: rec.get(k) for k in ("sid", "sub", "await_seen", "reload",
                                          "dom_plus10_bar", "store_pre_reload",
                                          "store_plus10", "store_plus30", "dom_after_reply",
                                          "judgement", "verdict_overall")},
                 ensure_ascii=False, indent=1))
# 补 bar 字段显读
print("bar_pre:", bool((rec["dom_pre_reload"] or {}).get("awaitingBar")),
      "bar_+10:", bool((rec["dom_plus10"] or {}).get("awaitingBar")),
      "bar_+30:", bool((rec["dom_plus30"] or {}).get("awaitingBar")))
print("saved:", path)
