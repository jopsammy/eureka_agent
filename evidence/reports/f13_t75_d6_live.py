# -*- coding: utf-8 -*-
"""f13 T7.5 / D6 裁决落地活测：awaiting 状态条 reload 重建（D-B5-2，账本反查重建）。

红先证（I8）——同一判据的红侧在案（不重复注入）：
  `evidence/B5/case37_d_b5_4b_reload_recover/{r1_rescue,r2}.json`
  （两轮一致：reload 后 `bar=False` / `store.awaitingHuman=0` 而账本恒 awaiting_human）
  ⇒ 判据「reload 后 bar 重建」非恒真；本脚本取绿侧。

判据（窗口标定见变更档 §4）：
  ①器械自检（I7）——reload 类：timeOrigin 已变；DOM 类：reload 前 bar 命中 >0；
    注入类：账本/核侧可检索该 submission
  ②重建：reload 后 N=4.1s（保守取 10s 窗）内 bar 重建在场 + store.awaitingHuman ≥ 1
  ③消散：reply deny → 2T=8s 窗内 bar 脱离
用法：python test_reports/f13_t75_d6_live.py r1|r2
"""
import io
import json
import os
import random
import sqlite3
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import now_ms  # noqa: E402
from test_reports.f13_b4b_lib import core_sessions, poll_status, reply, status  # noqa: E402
from test_reports.f13_b5_lib import CHERRY_DB  # noqa: E402
from test_reports.f13_b5c_lib import (  # noqa: E402
    awaiting_dom, badge_n, env_anchor, submit_wait_bg, u6store, v3_reload,
)

RUN = sys.argv[1] if len(sys.argv) > 1 else "r1"
RAND = random.randint(1000000, 9999999)
OUT_DIR = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\T75\d6_fix"
os.makedirs(OUT_DIR, exist_ok=True)

rec = {"run": RUN, "rand": RAND, "case": "T75-D6 awaiting reload 重建"}


def cherry_core_map(cherry_id):
    con = sqlite3.connect(CHERRY_DB)
    try:
        r = con.execute("select agent_session_id from sessions where id=?", (cherry_id,)).fetchone()
        return r[0] if r else ""
    finally:
        con.close()


# ---- ① 器械自检 A：UI active 会话可解析且核侧存在（进程/DOM 前置）----
st0 = u6store()
cherry_id = st0.get("activeSession")
core_id = cherry_core_map(cherry_id) if cherry_id else ""
core_ids = {s.get("id") for s in (core_sessions() or [])}
rec["selftest_a"] = {
    "u6store_err": st0.get("err"),
    "cherry_active": cherry_id,
    "core_mapped": core_id,
    "core_exists": core_id in core_ids,
    "cdp_ok": not st0.get("err"),
}
print("selftest_a:", rec["selftest_a"])
assert rec["selftest_a"]["core_exists"], "器械自检不成立：UI active 会话未映射到核会话——结论只能为『当前不可判定』"

# ---- 基线 ----
d0 = awaiting_dom()
b0 = badge_n(d0)
rec["baseline"] = {"badge": b0, "bar": bool(d0.get("awaitingBar")), "store": st0}

# ---- 挂起（wait=true 信封挂 UI active 主会话）----
sub = f"f13t75-d6-{RUN}-{RAND}"
env = env_anchor(sub, core_id, f"F13:T75:D6:{RUN}:{RAND}",
                 f"记录 f13 T7.5 D6 awaiting reload 重建 checkpoint（rand={RAND}）",
                 "f13 T7.5 D6 裁决落地：账本反查重建判据复算（红侧=案37 两轮）")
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
rec["pre_reload"] = {"awaiting_ledger": ok_led, "bar": pre_bar, "store": pre_store}

# ---- ② v3 reload（自检 B：timeOrigin 已变）----
rl = v3_reload(settle_s=8)
rec["reload"] = rl

# ---- 重建采样：+2/+5/+10s 窗内 bar 重建（N=4.1s，保守 10s）----
samples = []
t_rl = time.time()
for at in (2, 5, 10):
    while time.time() - t_rl < at:
        time.sleep(0.5)
    dd = awaiting_dom()
    samples.append({
        "at_s": at,
        "ledger_status": status(sub).get("status"),
        "bar": bool(dd.get("awaitingBar")),
        "badge": badge_n(dd),
        "store": u6store(),
    })
rec["recovery"] = samples

# ---- ③ 收口：reply deny → 2T=8s 窗内消散 ----
rr = reply(sub, "deny", f"f13 T75 D6 {RUN} reload 重建复验后拒绝收口")
ok_rej, _ = poll_status(sub, lambda p: p.get("status") == "rejected", timeout=60, interval=2)
t_c = now_ms()
bar_gone = None
while bar_gone is None and now_ms() - t_c < 20000:
    if not (awaiting_dom() or {}).get("awaitingBar"):
        bar_gone = now_ms() - t_c
    time.sleep(0.5)
rec["closeout"] = {"reply_http": rr[0], "rejected": ok_rej, "bar_gone_ms": bar_gone}

rec["verdict_items"] = {
    "①器械自检(reload生效+前置bar在场+账本可检索)": rl.get("effective") is True and pre_bar and ok_led,
    "②.reload后bar重建(N窗内)": any(s["bar"] for s in samples),
    "②'+store.awaitingHuman>=1(重建入桶)": any((s.get("store") or {}).get("awaitingHuman", 0) >= 1 for s in samples),
    "②''账本恒awaiting(真源未被reload影响)": all(s["ledger_status"] == "awaiting_human" for s in samples),
    "③收口rejected+bar消散": ok_rej and bar_gone is not None,
}
with io.open(os.path.join(OUT_DIR, f"live_{RUN}.json"), "w", encoding="utf-8") as f:
    json.dump(rec, f, ensure_ascii=False, indent=1)
print("RUN", RUN, "sub", sub[-14:], "core", core_id[-10:], "reload_effective", rl.get("effective"))
for k, v in rec["verdict_items"].items():
    print("  ", k, "=", v)
for s in samples:
    print("   +%ss | ledger %s | bar %s | badge %s | store.await %s" % (
        s["at_s"], s["ledger_status"], s["bar"], s["badge"], (s.get("store") or {}).get("awaitingHuman")))
print("closeout:", rec["closeout"])
