# -*- coding: utf-8 -*-
"""f13 B8 / D1 活测复验 · 面3 OB-9 r2（器械修正版）。

修正点（r1 教训）：
  1. adjudication center 是常驻条，在场≠差分——判据全改差分口径（badge/store/条/卡）。
  2. store 探针精确化：byQuestionId 按本伦 submission_id 直查（含 D6「已忽略」第三态
     status 分布），不再只看全局 pending 计数。
  3. 补 D6 reload 重建档：激活后 v3_reload → 重导航+重激活 → 复采（现行形态判据含
     reload 重建路径）。
  4. badge 消散判据仅在 badge 曾升时启用，否则记「不适用（未升）」。

用法：python test_reports/f13_b8_d1_face3_ob9_r2.py r2
证据 → evidence/B8/d1_live/face3_ob9/r2.json
"""
import json
import os
import random
import sqlite3
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4b_lib import poll_status, reply  # noqa: E402
from test_reports.f13_b4_lib import ledger_rows, u1_rows  # noqa: E402
from test_reports.f13_b5_lib import CHERRY_DB, cdp_eval_sync  # noqa: E402
from test_reports.f13_b5c_lib import (  # noqa: E402
    awaiting_dom, badge_n, brg_create_session, env_anchor, submit_wait_bg, v3_reload,
)

EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B8\d1_live"

STORE_PROBE = r"""
((needle) => {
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
  const s = store.getState();
  const u6 = s.u6Signal || {};
  const adj = s.u6Adjudication || {};
  const byQ = adj.byQuestionId || {};
  const statusHist = {};
  let mine = null;
  for (const [k, v] of Object.entries(byQ)) {
    const st = (v && v.status) || 'pending';
    statusHist[st] = (statusHist[st] || 0) + 1;
    if (v && (v.submission_id === needle || JSON.stringify(v).includes(needle))) {
      mine = {q: k.slice(0, 12), status: st, submission_id: v.submission_id, signal_id: v.signal_id || ''};
    }
  }
  const awaiting = u6.awaitingHuman || [];
  const myAwait = awaiting.filter(a => JSON.stringify(a).includes(needle));
  return JSON.stringify({
    awaitingHuman_n: awaiting.length, myAwaiting_n: myAwait.length,
    byQ_total: Object.keys(byQ).length, statusHist,
    mine_entry: mine,
  });
})"""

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


def store_probe(needle):
    try:
        return json.loads(cdp_eval_sync(f"({STORE_PROBE})({needle!r})"))
    except Exception as e:
        return {"err": str(e)[:150]}


def snap(needle):
    d = awaiting_dom()
    return {"badge": badge_n(d), "awaitingBar": bool(d.get("awaitingBar")),
            "questionCards": d.get("questionCards"), "cardList": d.get("cardList"),
            "elsewhereBanner": bool(d.get("elsewhereBanner")),
            "store": store_probe(needle)}


def main(run):
    rec = {"case": "b8_d1_face3_ob9", "run": run, "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
           "note": "器械修正版：全差分口径 + 精确 store 探针 + reload 重建档"}
    rand = random.randint(1000000, 9999999)

    # ---- 0) 桥接直建会话（零 UI 触点）+ 镜像登记确认 ----
    sid, code = brg_create_session("eureka")
    rec["create"] = {"sid": sid, "http": code}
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
        rec["verdict"] = "RED：桥接直建会话未被镜像登记"
        _save(rec, run)
        print(rec["verdict"])
        return

    sub = f"f13b8-d1-ob9-{run}-{rand}"
    rec["submission"] = sub

    # ---- 1) 基线 ----
    rec["baseline"] = {"u1": len(u1_rows()), "ledger": len(ledger_rows()), **snap(sub)}

    # ---- 2) 直投（wait=true 后台线程）----
    env = env_anchor(sub, sid, f"F13:B8:D1:OB9-{run}-{rand}",
                     f"OB-9 复验 r2：桥接直建会话 {sid[-8:]} 治理请示 UI 可达性（rand={rand}）",
                     "f13 B8 D1 面3 r2：OB-9 归零判据复算（含 reload 重建档）")
    env["wait"] = True
    box = submit_wait_bg(env)
    rec["t_submit"] = time.strftime("%H:%M:%S")

    # ---- 3) 账本 awaiting + 非激活档呈现差分 ----
    ok_led, pled = poll_status(sub, lambda p: p.get("status") == "awaiting_human", timeout=60, interval=2)
    rec["awaiting_ledger"] = {"seen": ok_led, "status": (pled or {}).get("status")}
    time.sleep(4)
    rec["nonactive"] = snap(sub)

    # ---- 4) 激活档：CDP 激活该会话（UI 可达性实证）后复采 ----
    cdp_eval_sync("location.hash = '#/agents'")
    time.sleep(2)
    act = json.loads(cdp_eval_sync(f"({ACTIVATE})({row['cherry_id']!r}, {row['agent_id']!r})"))
    time.sleep(5)
    rec["activate"] = act
    rec["active"] = snap(sub)

    # ---- 5) reload 重建档（D6 现行形态）----
    rec["reload"] = v3_reload(settle_s=8)
    cdp_eval_sync("location.hash = '#/agents'")
    time.sleep(2)
    act2 = json.loads(cdp_eval_sync(f"({ACTIVATE})({row['cherry_id']!r}, {row['agent_id']!r})"))
    time.sleep(5)
    rec["reactivate"] = act2
    rec["after_reload"] = snap(sub)

    # ---- 6) 裁决 deny 收口 + 消散 ----
    b_badge = rec["baseline"]["badge"]
    peak = max(rec["nonactive"]["badge"], rec["active"]["badge"], rec["after_reload"]["badge"])
    t_reply = time.time()
    rr = reply(sub, "deny", f"f13 B8 D1 面3 {run} 收口")
    ok_rej, prej = poll_status(sub, lambda p: p.get("status") == "rejected", timeout=60, interval=1)
    badge_gone_ms = None
    if peak > b_badge:
        while time.time() - t_reply < 20:
            if badge_n() <= b_badge:
                badge_gone_ms = round((time.time() - t_reply) * 1000)
                break
            time.sleep(1)
    rec["adjudicate"] = {"reply_http": rr[0], "rejected": ok_rej,
                         "final_status": (prej or {}).get("status"),
                         "badge_baseline": b_badge, "badge_peak": peak,
                         "badge_gone_ms": badge_gone_ms}
    for _ in range(30):
        if box["t_ret"]:
            break
        time.sleep(1)
    rec["wait_thread"] = {"returned": box["t_ret"] is not None,
                          "http": (box["result"] or {}).get("http") if box["result"] else None}
    rec["final_snap"] = snap(sub)

    # ---- 7) 判据归并（全差分/精确口径）----
    def presented(s):
        st = s.get("store") or {}
        return any([s.get("awaitingBar"), (s.get("questionCards") or 0) > 0,
                    st.get("myAwaiting_n", 0) > 0,
                    bool(st.get("mine_entry"))])
    rec["verdict_items"] = {
        "①镜像登记(UI可达前提)": row is not None,
        "②账本awaiting": ok_led,
        "②呈现(非激活档:卡/条/store精确命中任一)": presented(rec["nonactive"]),
        "②呈现(激活档)": presented(rec["active"]),
        "②呈现(reload重建档)": presented(rec["after_reload"]),
        "②store精确命中轨迹": {
            "nonactive": (rec["nonactive"]["store"] or {}).get("mine_entry"),
            "active": (rec["active"]["store"] or {}).get("mine_entry"),
            "after_reload": (rec["after_reload"]["store"] or {}).get("mine_entry"),
            "statusHist_after_reload": (rec["after_reload"]["store"] or {}).get("statusHist"),
        },
        "③可裁决(deny→rejected)": ok_rej,
        "③badge轨迹": f"baseline={b_badge} peak={peak} gone_ms={badge_gone_ms}",
        "④wait线程返回": rec["wait_thread"]["returned"],
    }
    _save(rec, run)
    print(json.dumps(rec["verdict_items"], ensure_ascii=False, indent=1, default=str))


def _save(rec, run):
    os.makedirs(os.path.join(EV, "face3_ob9"), exist_ok=True)
    path = os.path.join(EV, "face3_ob9", f"{run}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=1, default=str)
    print("saved:", path)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "r2")
