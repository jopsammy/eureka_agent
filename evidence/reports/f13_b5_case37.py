# -*- coding: utf-8 -*-
"""f13 B5 案37（D-B5-4b，CS-15 断连重连·轻量面）：awaiting 挂起中 reload 页面 →
恢复后状态一致（v3 reload 范式：timeOrigin 自校验，D-3a' guard 修复后）。
断开渲染层与桥接触点（杀核/杀桥/断 CDP）归 B6 故障注入，勿越界——本案为任务
指定的 reload 替代形态（渲染层↔状态源断开再恢复的最轻实现）。
判据：恢复后 awaiting 状态/请示卡与账本一致重建（账实一致）；挂起不因 reload
丢失或重复（计数恰 1）。
用法：python test_reports/f13_b5_case37.py r1|r2
"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import now_ms  # noqa: E402
from test_reports.f13_b4_lib import ledger_rows, u1_rows  # noqa: E402
from test_reports.f13_b4b_lib import poll_status, reply, status  # noqa: E402
from test_reports.f13_b5_lib import save  # noqa: E402
from test_reports.f13_b5c_lib import (  # noqa: E402
    awaiting_dom, badge_n, env_anchor, submit_wait_bg, u6store, v3_reload,
)

RUN = sys.argv[1] if len(sys.argv) > 1 else "r1"
import random  # noqa: E402
RAND = random.randint(1000000, 9999999)
UI_ACTIVE_CORE = "ses_f3347e160ffe8lyWqw2bAAZaK6"

rec = {"run": RUN, "rand": RAND}
u1_0, led_0 = len(u1_rows()), len(ledger_rows())
d0 = awaiting_dom()
b0 = badge_n(d0)
rec["baseline"] = {"u1_rows": u1_0, "ledger_rows": led_0, "badge": b0,
                   "store0": u6store()}

# ---- 挂起（wait=true，信封挂 active 主会话）----
sub = f"f13b5-c37-{RUN}-{RAND}"
env = env_anchor(sub, UI_ACTIVE_CORE, f"F13:B5:case37-{RUN}-{RAND}",
                 f"记录 f13 案37 reload 恢复一致性 checkpoint（rand={RAND}）",
                 "f13 B5 案37：CS-15 断连重连轻量面（reload 范式）判据复算")
env["wait"] = True
rec["submission"] = sub
box = submit_wait_bg(env)

ok_led, _ = poll_status(sub, lambda p: p.get("status") == "awaiting_human", timeout=60, interval=2)
pre_bar = False
t0w = time.time()
while time.time() - t0w < 40:
    if (awaiting_dom() or {}).get("awaitingBar"):
        pre_bar = True
        break
    time.sleep(2)
pre_store = u6store()
pre_badge = badge_n()
rec["pre_reload"] = {"awaiting_ledger": ok_led, "bar": pre_bar,
                     "badge": pre_badge, "badge_delta": pre_badge - b0,
                     "store": pre_store}

# ---- v3 reload（timeOrigin 自校验）----
rl = v3_reload(settle_s=8)
rec["reload"] = rl

# ---- 恢复采样 +10s/+30s（判据：一致重建 + 计数恰 1）----
samples = []
for wait_s, tag in ((10, "plus10s"), (20, "plus30s")):
    time.sleep(wait_s if tag == "plus10s" else 20)
    dd = awaiting_dom()
    st = status(sub)
    samples.append({
        "tag": tag,
        "ledger_status": st.get("status"),
        "bar": bool(dd.get("awaitingBar")),
        "badge": badge_n(dd),
        "submitBtns": dd.get("submitBtns"),
        "centerText": ((dd.get("adjudCenter") or {}).get("text") or "")[:60],
        "store": u6store(),
    })
rec["recovery"] = samples

# ---- 收口（deny，不留挂起）----
rr = reply(sub, "deny", f"f13-B5 case37 {RUN} reload 后拒绝收口")
ok_rej, prej = poll_status(sub, lambda p: p.get("status") == "rejected", timeout=60, interval=2)
t_r = now_ms()
bar_gone, badge_gone = None, None
while (bar_gone is None or badge_gone is None) and now_ms() - t_r < 20000:
    dd = awaiting_dom()
    if bar_gone is None and not dd.get("awaitingBar"):
        bar_gone = now_ms() - t_r
    if badge_gone is None and badge_n(dd) <= b0:
        badge_gone = now_ms() - t_r
    time.sleep(1)
for _ in range(20):
    if box["t_ret"]:
        break
    time.sleep(1)
rec["closeout"] = {"reply_http": rr[0], "rejected": ok_rej,
                   "bar_gone_ms": bar_gone, "badge_gone_ms": badge_gone,
                   "wait_returned": box["t_ret"] is not None}

s10, s30 = samples[0], samples[1]
rec["verdict_items"] = {
    "reload_effective(timeOrigin变)": rl.get("effective") is True,
    "挂起前bar在场+badge恰+1": pre_bar and pre_badge - b0 == 1,
    "恢复后账本仍awaiting(真源不变)": s10["ledger_status"] == "awaiting_human"
    and s30["ledger_status"] == "awaiting_human",
    "恢复后bar重建在场": s30.get("bar") is True,
    "恢复后badge恰+1(不丢不重)": (s10.get("badge", -1) - b0 == 1) or (s30.get("badge", -1) - b0 == 1),
    "恢复后store awaiting恰1(不丢不重)": ((s30.get("store") or {}).get("awaitingHuman") == 1),
    "收口rejected+消散": ok_rej and badge_gone is not None,
}
save(f"case37_d_b5_4b_reload_recover/{RUN}.json", rec)
print("RUN", RUN, "sub", sub[-12:], "reload:", rl.get("effective"))
for k, v in rec["verdict_items"].items():
    print(" ", k, "=", v)
print("pre:", {k: rec["pre_reload"][k] for k in ("bar", "badge", "badge_delta")})
for s_ in samples:
    print(" ", s_["tag"], "| ledger:", s_["ledger_status"], "| bar:", s_["bar"],
          "| badge:", s_["badge"], "| store.await:", (s_.get("store") or {}).get("awaitingHuman"))
print("closeout:", rec["closeout"])
