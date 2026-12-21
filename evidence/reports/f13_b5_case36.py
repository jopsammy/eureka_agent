# -*- coding: utf-8 -*-
"""f13 B5 案36（D-B5-4a，CS-15 awaiting_human 长挂 ≥60s + ④-8 状态条 + ②-3 阻塞中重喂）：
wait=true anchor 直投（信封 session_id=UI active 主会话——u6 信号渲染前提=该会话
AgentSessionMessages 常驻订阅在场，案34 归因），不裁决挂起 90s（>60s 实机分钟级）。
判据：①awaiting 在账本/U6 稳定在场（等值：60s 前后状态不变）②④-8 状态条：出现
（结构 DOM：u6-awaiting-human role=status 琥珀金）+锁态呈现（amber class + 裁决中心
badge pendingCount）+无第二裁决入口（裁决控件唯一）③90s 后裁决 deny → 状态条同步
消散（D-B4-B 修复后 ≤8s 窗，超窗即红）+挂起解除（账本 human_rejected）④T16 候选②
素材 A + ②-3：挂起中另开会话重喂（等值：marker 回复命中）+ 显式标记渲染与消散
（结构：awaiting 条/banner 面 + store 桶）。
用法：python test_reports/f13_b5_case36.py r1|r2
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
    awaiting_dom, badge_n, brg_create_session, env_anchor, fire_prompt_async,
    marker_hit, submit_wait_bg, u6store,
)

RUN = sys.argv[1] if len(sys.argv) > 1 else "r1"
import random  # noqa: E402
RAND = random.randint(1000000, 9999999)
# UI active 主会话（u6 信号渲染前提：AgentSessionMessages 常驻订阅在场——案34 归因）
UI_ACTIVE_CORE = "ses_f3347e160ffe8lyWqw2bAAZaK6"
HANG_S = 90  # ≥60s 实机长挂

rec = {"run": RUN, "rand": RAND, "hang_s": HANG_S, "ui_active_core": UI_ACTIVE_CORE}
u1_0, led_0 = len(u1_rows()), len(ledger_rows())
d0 = awaiting_dom()
rec["baseline"] = {"u1_rows": u1_0, "ledger_rows": led_0, "badge": badge_n(d0),
                   "dom0_keys": {k: bool(d0.get(k)) for k in ("awaitingBar", "adjudCenter", "elsewhereBanner")},
                   "store0": u6store()}

# ---- wait=true 直投（后台线程阻塞至终态；enter 信号发布=awaiting 条渲染源）----
sub = f"f13b5-c36-{RUN}-{RAND}"
env = env_anchor(sub, UI_ACTIVE_CORE, f"F13:B5:case36-{RUN}-{RAND}",
                 f"记录 f13 案36 awaiting 长挂 checkpoint（rand={RAND}）",
                 "f13 B5 案36：CS-15 长挂/④-8 状态条/②-3 重喂判据复算")
env["wait"] = True
rec["submission"] = sub
box = submit_wait_bg(env)
t_submit = now_ms()
rec["t_submit"] = t_submit

# ---- awaiting 双源出现（账本 + DOM 条）----
ok_led, pled = poll_status(sub, lambda p: p.get("status") == "awaiting_human", timeout=60, interval=2)
t_await_led = now_ms()
dom_seen, dom_sample, dom_t = False, None, None
deadline = time.time() + 40
while time.time() < deadline:
    dd = awaiting_dom()
    if dd.get("awaitingBar"):
        dom_seen, dom_sample, dom_t = True, dd, now_ms()
        break
    time.sleep(2)
rec["awaiting_seen"] = {"ledger": ok_led, "dom_bar": dom_seen,
                        "ledger_ms": t_await_led - t_submit,
                        "dom_bar_ms": (dom_t - t_submit) if dom_t else None}
s1 = status(sub)
rec["status_at_hold_start"] = s1.get("status")

# ---- ④-8 状态条结构采样（出现 + 锁态 + 无第二裁决入口）----
dd1 = awaiting_dom()
st1 = u6store()
rec["s48_sample"] = {
    "bar": dd1.get("awaitingBar"),
    "center": dd1.get("adjudCenter"),
    "badgeText": dd1.get("badgeText"),
    "submitBtns": dd1.get("submitBtns"),
    "questionCards": dd1.get("questionCards"),
    "cardList": dd1.get("cardList"),
    "store": st1,
}

# ---- 长挂 90s（判据①等值：60s 前后状态不变；T16 素材：核/DOM 时间线）----
# ②-3 阻塞中重喂：hold 循环 t≈35s 处后台线程执行（另开会话 + 桥接 prompt 轻量问答），
# 与挂起共存（时间窗重叠），循环结束 join 取结果。
import threading  # noqa: E402

MK = f"f13-c36-{RUN}-refeed-mk"
refeed_box = {"sid": "", "done": None, "hit": None, "snaps": None, "t_start": None, "t_end": None}


def _refeed():
    refeed_box["t_start"] = time.time()
    s2, c2 = brg_create_session("eureka")
    refeed_box["sid"] = s2
    refeed_box["create_http"] = c2
    if not s2:
        refeed_box["err"] = "create failed"
        refeed_box["t_end"] = time.time()
        return
    fire_prompt_async(s2, f"只回复这一行文本：{MK}")
    tt0 = now_ms()
    d_, h_, sp_ = marker_hit(s2, MK, tt0, timeout=180, interval=4)
    refeed_box["done"], refeed_box["hit"], refeed_box["snaps"] = d_, h_, sp_
    refeed_box["t_end"] = time.time()


refeed_th = None
timeline = []
t_hold0 = time.time()
mid_status_60 = None
while time.time() - t_hold0 < HANG_S:
    el = round(time.time() - t_hold0, 1)
    if abs(el - 35) < 1.0 and refeed_th is None:
        refeed_th = threading.Thread(target=_refeed, daemon=True)
        refeed_th.start()
        refeed_box["fired_at_s"] = el
    if abs(el - 30) < 1.5 or abs(el - 60) < 1.5 or abs(el - 88) < 1.5:
        try:
            stx = status(sub).get("status")
        except Exception:
            stx = "ERR"
        dd = awaiting_dom()
        timeline.append({"t": el, "ledger_status": stx,
                         "bar": bool(dd.get("awaitingBar")),
                         "badge": badge_n(dd),
                         "refeed_done": refeed_box["done"]})
        if abs(el - 60) < 1.5:
            mid_status_60 = stx
    time.sleep(1)
rec["hold_timeline"] = timeline
rec["status_at_60s"] = mid_status_60
rec["marker"] = MK

# ---- ②-3 重喂结果 join + 显式标记面（当前 active=阻塞会话 → banner 设计内不显示，----
# 自身阻塞由 awaiting 条接管；store 桶在场性 + 折叠输入承证；切视图 banner 面 → 归判读注记）
if refeed_th is not None:
    refeed_th.join(timeout=180)
rec["refeed"] = {k: refeed_box.get(k) for k in
                 ("sid", "create_http", "fired_at_s", "done", "hit", "t_start", "t_end", "err")}
rec["refeed"]["dur_s"] = round((refeed_box.get("t_end") or 0) - (refeed_box.get("t_start") or 0), 1)
rec["marker_check"] = {"during_hang": refeed_box.get("hit") is True and refeed_box.get("done") is True,
                       "fired_while_awaiting": refeed_box.get("fired_at_s") is not None
                       and refeed_box.get("fired_at_s") < HANG_S}

# ---- 裁决 deny + 三面消散计时（判据③）----
t_reply = now_ms()
rr = reply(sub, "deny", f"f13-B5 case36 {RUN} 长挂后拒绝收口（挂起 {HANG_S}s）")
ok_rej, prej = poll_status(sub, lambda p: p.get("status") == "rejected", timeout=60, interval=1)
t_rej_led = now_ms()
# DOM 面消散轮询（badge + awaiting 条，1s 步进）
bar_gone_ms, badge_gone_ms = None, None
b0 = rec["baseline"]["badge"]
while (bar_gone_ms is None or badge_gone_ms is None) and now_ms() - t_reply < 30000:
    dd = awaiting_dom()
    if bar_gone_ms is None and not dd.get("awaitingBar"):
        bar_gone_ms = now_ms() - t_reply
    if badge_gone_ms is None and badge_n(dd) <= b0:
        badge_gone_ms = now_ms() - t_reply
    if bar_gone_ms is not None and badge_gone_ms is not None:
        break
    time.sleep(1)
rec["adjudicate"] = {
    "reply": [rr[0], (rr[1] or {}).get("ok") if isinstance(rr[1], dict) else rr[1]],
    "rejected_seen": ok_rej, "final_status": (prej or {}).get("status"),
    "ledger_reject_ms": t_rej_led - t_reply,
    "bar_gone_ms": bar_gone_ms, "badge_gone_ms": badge_gone_ms,
}
# wait 线程返回（P2d clear 终态）
for _ in range(30):
    if box["t_ret"]:
        break
    time.sleep(1)
rec["wait_thread"] = {"returned": box["t_ret"] is not None,
                      "result_http": (box["result"] or {}).get("http") if box["result"] else None,
                      "error": box["error"],
                      "total_ms": (box["t_ret"] or now_ms()) - t_submit}
rec["dom_after"] = {k: bool((awaiting_dom() or {}).get(k)) for k in ("awaitingBar", "elsewhereBanner")}
rec["store_after"] = u6store()

rec["verdict_items"] = {
    "①账本awaiting在场(hold起)": ok_led,
    "①60s前后状态等值不变": mid_status_60 == "awaiting_human"
    and rec["status_at_hold_start"] == "awaiting_human",
    "②状态条出现(DOM u6-awaiting-human)": bool(dom_seen),
    "②锁态呈现(amber+role=status+中心badge)": dom_seen
    and "gov-block--awaiting-human" in str(((dom_sample or {}).get("awaitingBar") or {}).get("cls"))
    and "status" == str(((dom_sample or {}).get("awaitingBar") or {}).get("role"))
    and bool(dd1.get("adjudCenter")),
    "②无第二裁决入口(提交控件≤1)": (dd1.get("submitBtns") or 0) <= 1,
    "③挂起解除(rejected)": ok_rej and (prej or {}).get("status") == "rejected",
    "③badge消散≤8s": badge_gone_ms is not None and badge_gone_ms <= 8000,
    "③awaiting条消散记录": bar_gone_ms,
    "④wait线程返回(P2d clear)": box["t_ret"] is not None,
    "④_②-3重喂正常响应(挂起中)": rec["marker_check"]["during_hang"]
    and rec["marker_check"]["fired_while_awaiting"],
    "④_②-3显式标记面(awaiting条在场承证)": bool(dom_seen)
    and all(p.get("bar") for p in timeline if p.get("t", 0) >= 30),
}
save(f"case36_d_b5_4a_awaiting_hang/{RUN}.json", rec)
print("RUN", RUN, "sub", sub[-12:])
for k, v in rec["verdict_items"].items():
    print(" ", k, "=", v)
print("awaiting_seen:", rec["awaiting_seen"])
print("adjudicate:", {k: rec["adjudicate"][k] for k in ("rejected_seen", "final_status", "bar_gone_ms", "badge_gone_ms")})
print("timeline:", timeline)
