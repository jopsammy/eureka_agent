# -*- coding: utf-8 -*-
"""f13 B8 / D1 活测复验 · 面3 OB-9归零（桥接直建未触 UI 会话 + 直投治理请示 → UI 可见可裁决）。

触发路径：桥接 POST /api/session 直建核会话（零 UI 触点）→ 等镜像登记行 →
  POST /api/governance/submit（anchor 信封，session_id=该核会话，wait=true 后台线程）。
判据（现行形态，参照案36 判据族 + D6「已忽略」第三态/reload 重建）：
  ① 会话已被镜像登记（UI 可达性前提：agents.db 行在场且 source 使主列表可见）
  ② badge/卡/awaiting 条差分：awaiting_dom + u6store + badge_n 差分（基线 → awaiting 期间）
  ③ 可裁决：reply deny → 账本 rejected + 呈现消散
  若 ② 零差分（非激活会话不渲染 awaiting 条——案34 归因形态可能仍在），
  升级档：CDP 激活该会话（UI 可达性实证）后复采，分档如实记录。
RED（历史红侧指针）：OB-9 改前 = evidence/B5/case34（桥接直投非 UI 会话零呈现不可裁决）；
  反事实自检 = 直投前该会话零 UI 触点（href/激活记录不含它）。

用法：python test_reports/f13_b8_d1_face3_ob9.py r1|r2 [kernel_sid]
  r1 复用 step6 预留会话（envcheck.json ob9_session_for_face3）；r2 新建。
证据 → evidence/B8/d1_live/face3_ob9/<run>.json
"""
import json
import os
import random
import sqlite3
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4b_lib import poll_status, reply, status  # noqa: E402
from test_reports.f13_b4_lib import ledger_rows, u1_rows  # noqa: E402
from test_reports.f13_b5_lib import CHERRY_DB, cdp_eval_sync  # noqa: E402
from test_reports.f13_b5c_lib import (  # noqa: E402
    awaiting_dom, badge_n, brg_create_session, env_anchor, submit_wait_bg, u6store,
)

EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B8\d1_live"
ENVCHECK = os.path.join(EV, "step6", "envcheck.json")

ACTIVATE = r"""
((cherryId, agentId) => {
  const rootEl = document.getElementById('root');
  const fkey = rootEl && Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));
  if (!fkey) return JSON.stringify({err: 'no container'});
  let f = rootEl[fkey]; let store = null; let hop = 0;
  while (f && hop < 4000 && !store) {
    if (f.memoizedProps && f.memoizedProps.store && typeof f.memoizedProps.store.getState === 'function') { store = f.memoizedProps.store; break; }
    f = f.child ?? f.sibling ?? (f.return ? f.return.sibling : null);
    hop++;
  }
  if (!store) return JSON.stringify({err: 'no store'});
  const chat0 = (store.getState().runtime || {}).chat || {};
  const aid = agentId || chat0.activeAgentId;
  if (!aid) return JSON.stringify({err: 'no activeAgentId'});
  store.dispatch({type: 'runtime/setActiveSessionIdAction', payload: {agentId: aid, sessionId: cherryId}});
  const chat1 = (store.getState().runtime || {}).chat || {};
  return JSON.stringify({ok: true, agentId: aid, active_after: (chat1.activeSessionIdMap || {})[aid] || null});
})"""


def db_row(kid):
    con = sqlite3.connect(CHERRY_DB)
    try:
        r = con.execute(
            "select id, agent_id, name, parent_session_id, source, configuration "
            "from sessions where agent_session_id=?", (kid,)).fetchone()
        return ({"cherry_id": r[0], "agent_id": r[1], "name": r[2],
                 "parent_session_id": r[3], "source": r[4], "configuration": r[5]} if r else None)
    finally:
        con.close()


def snap():
    d = awaiting_dom()
    return {"dom": d, "badge": badge_n(d), "store": u6store()}


def main(run, preset_sid=None):
    rec = {"case": "b8_d1_face3_ob9", "run": run, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    rand = random.randint(1000000, 9999999)

    # ---- 0) 会话：r1 复用 step6 预留；否则新建（均桥接直建、零 UI 触点）----
    sid = preset_sid
    if not sid:
        sid, code = brg_create_session("eureka")
        rec["create"] = {"sid": sid, "http": code}
    rec["sid"] = sid
    # 等镜像登记行（tap 行为证据二次确认）
    row = None
    t0 = time.time()
    while time.time() - t0 < 25:
        row = db_row(sid)
        if row:
            break
        time.sleep(1.5)
    rec["mirror_row"] = row
    rec["mirror_latency_s"] = round(time.time() - t0, 1) if row else None
    if not row:
        rec["verdict"] = "RED：桥接直建会话未被镜像登记（UI 可达性前提不成立）"
        _save(rec, run)
        print(rec["verdict"])
        return
    # 反事实自检：该会话零 UI 触点——redux active 不是它
    try:
        st = u6store()
        rec["zero_ui_touch_check"] = {"store_activeSession": st.get("activeSession"),
                                      "is_target": st.get("activeSession") == row["cherry_id"]}
    except Exception as e:
        rec["zero_ui_touch_check"] = {"err": str(e)[:100]}

    # ---- 1) 基线 ----
    u1_0, led_0 = len(u1_rows()), len(ledger_rows())
    rec["baseline"] = {"u1": u1_0, "ledger": led_0, **snap()}

    # ---- 2) 直投 anchor 信封（wait=true 后台线程）----
    sub = f"f13b8-d1-ob9-{run}-{rand}"
    env = env_anchor(sub, sid, f"F13:B8:D1:OB9-{run}-{rand}",
                     f"OB-9 复验：桥接直建会话 {sid[-8:]} 的治理请示 UI 可达性（rand={rand}）",
                     "f13 B8 D1 面3：OB-9 归零判据复算")
    env["wait"] = True
    rec["submission"] = sub
    box = submit_wait_bg(env)
    rec["t_submit"] = time.strftime("%H:%M:%S")

    # ---- 3) awaiting 双源 + 呈现差分（非激活档）----
    ok_led, pled = poll_status(sub, lambda p: p.get("status") == "awaiting_human", timeout=60, interval=2)
    rec["awaiting_ledger"] = {"seen": ok_led, "status": (pled or {}).get("status")}
    samples = []
    deadline = time.time() + 30
    while time.time() - deadline < 0 and len(samples) < 12:
        samples.append(snap())
        time.sleep(2.5)
    rec["samples_nonactive"] = samples
    b = rec["baseline"]
    last = samples[-1] if samples else snap()
    rec["diff_nonactive"] = {
        "badge_delta": (last.get("badge") or 0) - (b.get("badge") or 0),
        "awaitingBar": bool((last.get("dom") or {}).get("awaitingBar")),
        "questionCards": (last.get("dom") or {}).get("questionCards"),
        "adjudCenter": bool((last.get("dom") or {}).get("adjudCenter")),
        "store_awaitingHuman": (last.get("store") or {}).get("awaitingHuman"),
        "store_adjPending": (last.get("store") or {}).get("adjPending"),
        "store_awaitingHuman_delta": ((last.get("store") or {}).get("awaitingHuman") or 0)
                                     - ((b.get("store") or {}).get("awaitingHuman") or 0),
        "store_adjPending_delta": ((last.get("store") or {}).get("adjPending") or 0)
                                  - ((b.get("store") or {}).get("adjPending") or 0),
    }

    # ---- 4) 升级档：CDP 激活该会话（UI 可达性实证）后复采 ----
    cdp_eval_sync("location.hash = '#/agents'")
    time.sleep(2)
    act = json.loads(cdp_eval_sync(f"({ACTIVATE})({row['cherry_id']!r}, {row['agent_id']!r})"))
    rec["activate_escalation"] = act
    time.sleep(4)
    act_snap = snap()
    rec["diff_active"] = {
        "active_ok": act.get("active_after") == row["cherry_id"],
        "badge": act_snap.get("badge"),
        "awaitingBar": (act_snap.get("dom") or {}).get("awaitingBar"),
        "questionCards": (act_snap.get("dom") or {}).get("questionCards"),
        "cardList": (act_snap.get("dom") or {}).get("cardList"),
        "adjudCenter": bool((act_snap.get("dom") or {}).get("adjudCenter")),
        "store_awaitingHuman": (act_snap.get("store") or {}).get("awaitingHuman"),
        "store_adjPending": (act_snap.get("store") or {}).get("adjPending"),
        "store_awaitingTail": (act_snap.get("store") or {}).get("awaitingTail"),
    }

    # ---- 5) 裁决 deny 收口 + 消散 ----
    t_reply = time.time()
    rr = reply(sub, "deny", f"f13 B8 D1 面3 {run} 收口")
    ok_rej, prej = poll_status(sub, lambda p: p.get("status") == "rejected", timeout=60, interval=1)
    # badge 消散（基线口径）
    badge_gone_ms = None
    while time.time() - t_reply < 20:
        if badge_n() <= (b.get("badge") or 0):
            badge_gone_ms = round((time.time() - t_reply) * 1000)
            break
        time.sleep(1)
    rec["adjudicate"] = {"reply_http": rr[0], "rejected": ok_rej,
                         "final_status": (prej or {}).get("status"),
                         "badge_gone_ms": badge_gone_ms}
    for _ in range(30):
        if box["t_ret"]:
            break
        time.sleep(1)
    rec["wait_thread"] = {"returned": box["t_ret"] is not None,
                          "http": (box["result"] or {}).get("http") if box["result"] else None}

    # ---- 6) 判据归并 ----
    dn = rec["diff_nonactive"]
    da = rec["diff_active"]
    rec["verdict_items"] = {
        "①镜像登记(UI可达前提)": row is not None,
        "①零UI触点自检": rec["zero_ui_touch_check"].get("is_target") is False,
        "②账本awaiting": ok_led,
        "②呈现差分(非激活档:badge/store/条任一)": any([
            (dn.get("badge_delta") or 0) > 0,
            (dn.get("store_awaitingHuman_delta") or 0) > 0,
            (dn.get("store_adjPending_delta") or 0) > 0,
            dn.get("awaitingBar")]),
        "②呈现差分(激活档:卡/条/中心任一)": any([
            (da.get("questionCards") or 0) > 0, bool(da.get("awaitingBar")),
            da.get("adjudCenter")]),
        "③可裁决(deny→rejected)": ok_rej,
        "③badge消散≤20s": badge_gone_ms is not None,
        "④wait线程返回": rec["wait_thread"]["returned"],
    }
    rec["verdict"] = "GREEN" if all(rec["verdict_items"].values()) else "部分红——见 verdict_items"
    _save(rec, run)
    print(json.dumps(rec["verdict_items"], ensure_ascii=False, indent=1))
    print("diff_nonactive:", json.dumps(dn, ensure_ascii=False))
    print("diff_active:", json.dumps(da, ensure_ascii=False)[:500])


def _save(rec, run):
    os.makedirs(os.path.join(EV, "face3_ob9"), exist_ok=True)
    path = os.path.join(EV, "face3_ob9", f"{run}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=1, default=str)
    print("saved:", path)


if __name__ == "__main__":
    run = sys.argv[1] if len(sys.argv) > 1 else "r1"
    preset = sys.argv[2] if len(sys.argv) > 2 else None
    if not preset and run == "r1":
        try:
            with open(ENVCHECK, encoding="utf-8") as f:
                preset = json.load(f).get("ob9_session_for_face3")
        except Exception:
            preset = None
    main(run, preset)
