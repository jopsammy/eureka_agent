# -*- coding: utf-8 -*-
"""f13 B7 案59 GES 通道复活试验：UI 通路（textarea+Enter，OB-8 仅空闲态可用）
发轻量 marker → runInvocation → registerSessionRelay+subscribeTurn+
waitUntilConnected(SSE_CONNECT_TIMEOUT)。判读：
  - 回合正常完成 + channelAlive 翻 true → 通道复活（悬挂排除，恢复消费链）；
  - typed 'Global event stream connect timeout' → 重连 fetch 悬挂实锤；
  - 其他 error → 记录归因。
复活成功后即时验证 u6 消费链：一发 wait=true 信封 → awaitingHuman==1 → deny 收口。
"""
import json
import random
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import is_done, messages, new_msgs, now_ms  # noqa: E402
from test_reports.f13_b4b_lib import poll_status, reply  # noqa: E402
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b5c_lib import env_anchor, submit_wait_bg, u6store  # noqa: E402
from test_reports.f13_b6_lib import ui_send  # noqa: E402
from test_reports.f13_b7_lib import save  # noqa: E402

ALIVE = r"""
(async () => {
  try {
    const s = await window.api.blackbox.getSnapshot();
    return JSON.stringify({channelAlive: (s.snapshot||{}).eventTail?.channelAlive ?? null});
  } catch (e) { return JSON.stringify({err: String(e).slice(0,100)}); }
})()"""


def alive():
    try:
        return json.loads(cdp_eval_sync(ALIVE))
    except Exception as e:
        return {"err": str(e)[:120]}


rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "alive_before": alive()}
rand = random.randint(10**6, 10**7 - 1)
mk = f"REVIVE-C59-{rand}"
t0 = now_ms()
rec["marker"] = mk
rec["ui_send"] = ui_send(f"只回复这一行文本，不要做任何其他事：{mk}")

# 等回合：核侧 marker 命中（bridge prompt 面不通——UI invoke 是唯一驱动；判据经核消息）
hit, done = False, False
snaps = []
deadline = time.time() + 120
while time.time() < deadline:
    try:
        m0 = new_msgs(messages("ses_f3347e160ffe8lyWqw2bAAZaK6"), t0 - 30000)
        blob = " ".join((p.get("text") or "") for m in m0 for p in m.get("parts", [])
                        if p.get("type") == "text")
        hit = mk in blob
        done = is_done(m0)
        snaps.append({"n": len(m0), "hit": hit, "done": done})
        if hit and done:
            break
    except Exception as e:
        snaps.append({"err": str(e)[:80]})
    time.sleep(3)
rec["round"] = {"hit": hit, "done": done, "elapsed_s": round(time.time() - t0, 1)}
rec["alive_after_round"] = alive()

# DOM 消息面增长（live 链复活的渲染侧证据）
MSG = r"""
(() => {
  const mc = document.querySelector('[class*="messages-container"], [class*="message-list"], #messages');
  return JSON.stringify({msgsTextLen: mc ? (mc.textContent||'').length : -1});
})()"""
try:
    rec["dom_msgs"] = json.loads(cdp_eval_sync(MSG))
except Exception as e:
    rec["dom_msgs"] = {"err": str(e)[:100]}

# 复活成功 → u6 消费链即时验证（一发信封）
if (rec["alive_after_round"].get("channelAlive") is True) or (hit and done):
    sub = f"f13b7-c59rv-{rand}"
    env = env_anchor(sub, "ses_f3347e160ffe8lyWqw2bAAZaK6",
                     f"F13:B7:case59-revive-{rand}",
                     f"案59 通道复活验证信封（rand={rand}）",
                     "f13 B7 案59：GES 复活后 u6 消费链验证")
    env["wait"] = True
    box = submit_wait_bg(env)
    ok_aw, _ = poll_status(sub, lambda p: p.get("status") == "awaiting_human",
                           timeout=60, interval=2)
    time.sleep(3)
    st = u6store()
    rec["smoke"] = {"sub": sub, "awaiting_seen": ok_aw,
                    "awaitingHuman": st.get("awaitingHuman"),
                    "adjPending": st.get("adjPending")}
    rr = str(reply(sub, "deny", "f13 B7 案59 复活验证收口"))[:80]
    ok_rej, _ = poll_status(sub, lambda p: p.get("status") == "rejected",
                            timeout=60, interval=2)
    t_reply = now_ms()
    gone = None
    while now_ms() - t_reply < 30000:
        s2 = u6store()
        if s2.get("awaitingHuman") == 0:
            gone = now_ms() - t_reply
            break
        time.sleep(1)
    rec["smoke"].update({"reply": rr, "rejected_seen": ok_rej, "bar_gone_ms": gone})

save("case59_x2_dualpending/revive_ges.json", rec)
print(json.dumps(rec, ensure_ascii=False, indent=1)[:1600])
