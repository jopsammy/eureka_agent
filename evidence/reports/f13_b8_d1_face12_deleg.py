# -*- coding: utf-8 -*-
"""f13 B8 / D1 活测复验 · 面1 F6-γ归零 + 面2 F5归零（共用同一 task 委派回合）。

面1 判据（集合+结构+等值）：
  桥接 prompt 驱动 UI active 主会话 → agent 用 task 工具拉起子会话 →
  agents.db 出现该子会话登记行：agent_session_id 等值核子会话 id + source='delegation'
  + parent_session_id == 父 cherry id（锚点正确）。出生即登记 vs 自愈后补均如实记录
  （首见采样含 parent_session_id 快照）。
面2 判据（计数差分 ≥+1）：
  useChildSessions 数据面（API server GET /agents/:agentId/sessions/:sessionId/children）
  + 委派区 DOM（deleg_count_dom / deleg_zone_dom）对 task 子会话有结构化呈现。
  DOM 刷新分两档记录：回合后自动出现 vs 强制重挂载后出现（useChildSessions 仅在
  mount/SUBAGENT_MANIFESTED 时重拉——镜像登记不产生该事件，属观测如实记录点）。

RED（历史红侧指针）：F6-γ/F5 改前 = evidence/B5/case25·26·29（task 子会话零登记/
  零结构化呈现）；本脚本反事实自检 = 不存在的子会话 id 查 DB 必须无行。

用法：python test_reports/f13_b8_d1_face12_deleg.py r1|r2
证据 → evidence/B8/d1_live/face1_f6g/<run>.json + face2_f5/<run>.json
"""
import json
import os
import random
import re
import sqlite3
import string
import sys
import time
import urllib.request

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import messages, new_msgs, now_ms, sessions, wait_done, is_done  # noqa: E402
from test_reports.f13_b4_lib import brg_post, log_new_rows, log_size  # noqa: E402
from test_reports.f13_b5_lib import (  # noqa: E402
    CHERRY_DB, cdp_eval_sync, core_children_of, core_permission_reply, deleg_count_dom,
    deleg_zone_dom,
)

EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B8\d1_live"
ENVCHECK = os.path.join(EV, "step6", "envcheck.json")

ASK_RE = re.compile(r"message=asking id=(per_\S+) permission=(\S+) patterns=")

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
  const st0 = store.getState();
  const chat0 = (st0.runtime || {}).chat || {};
  const aid = agentId || chat0.activeAgentId;
  if (!aid) return JSON.stringify({err: 'no activeAgentId'});
  store.dispatch({type: 'runtime/setActiveSessionIdAction', payload: {agentId: aid, sessionId: cherryId}});
  const st1 = store.getState();
  const chat1 = (st1.runtime || {}).chat || {};
  const apisrv = (st1.settings || {}).apiServer || {};
  return JSON.stringify({ok: true, agentId: aid,
    active_after: (chat1.activeSessionIdMap || {})[aid] || null,
    apiPort: apisrv.port || null, apiKey: apisrv.apiKey || null});
})"""

CLICK_SESSIONS_TAB = r"""
(() => {
  const btn = [...document.querySelectorAll('button')].find(b => (b.textContent || '').trim() === '会话'
    && b.getBoundingClientRect().height > 5);
  if (!btn) return JSON.stringify({ok: false, why: 'no_tab'});
  btn.dispatchEvent(new MouseEvent('click', {bubbles: true}));
  return JSON.stringify({ok: true});
})()"""


def rnd6():
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=6))


def db_row_for_kernel(kid):
    con = sqlite3.connect(CHERRY_DB)
    try:
        r = con.execute(
            "select id, name, agent_session_id, parent_session_id, source, configuration, created_at "
            "from sessions where agent_session_id=?", (kid,)).fetchone()
        if not r:
            return None
        return {"cherry_id": r[0], "name": r[1], "agent_session_id": r[2],
                "parent_session_id": r[3], "source": r[4], "configuration": r[5],
                "created_at": r[6]}
    finally:
        con.close()


def api_children_count(port, key, agent_id, parent_cherry_id):
    url = f"http://127.0.0.1:{port}/v1/agents/{agent_id}/sessions/{parent_cherry_id}/children"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {key}"})
    try:
        r = urllib.request.urlopen(req, timeout=15)
        body = json.loads(r.read().decode("utf-8"))
        data = body.get("data") if isinstance(body, dict) else body
        return {"http": r.status, "n": len(data) if isinstance(data, list) else None,
                "ids": [c.get("id") for c in data][:10] if isinstance(data, list) else None,
                "sources": [c.get("source") for c in data][:10] if isinstance(data, list) else None}
    except Exception as e:
        return {"err": str(e)[:150]}


def main(run):
    rec = {"case": "b8_d1_face12", "run": run, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    marker = "READY-B8D1-" + rnd6()
    rec["marker"] = marker

    # ---- 0) 选父会话：已登记主会话（排除面3预留的 OB-9 会话），核侧在场 ----
    ob9_cherry = None
    try:
        with open(ENVCHECK, encoding="utf-8") as f:
            ob9_sid = json.load(f).get("ob9_session_for_face3")
        if ob9_sid:
            row = db_row_for_kernel(ob9_sid)
            ob9_cherry = (row or {}).get("cherry_id")
    except Exception:
        pass
    core_ids = {s.get("id") for s in sessions()}
    con = sqlite3.connect(CHERRY_DB)
    rows = con.execute(
        "select id, agent_id, agent_session_id, updated_at from sessions "
        "where agent_session_id is not null and agent_session_id != '' "
        "and parent_session_id is null order by updated_at desc limit 30").fetchall()
    con.close()
    cherry_id = agent_id = sid = None
    for cid, aid, asid, _u in rows:
        if asid in core_ids and cid != ob9_cherry:
            cherry_id, agent_id, sid = cid, aid, asid
            break
    rec["parent"] = {"cherry_id": cherry_id, "agent_id": agent_id, "core_sid": sid,
                     "excluded_ob9": ob9_cherry}
    if not sid:
        rec["verdict"] = "场景失效：无可用已登记主会话（核侧在场）"
        _save(rec, run)
        return

    # 反事实自检（红先证面）：不存在的核 id 查登记簿必须无行
    rec["red_probe"] = {"bogus_db_row": db_row_for_kernel("ses___b8d1_no_such___"),
                        "pass": db_row_for_kernel("ses___b8d1_no_such___") is None}

    # ---- 1) CDP 激活（等价 UI 点选）+ 器械自检 ----
    cdp_eval_sync("location.hash = '#/agents'")
    time.sleep(2)
    act = json.loads(cdp_eval_sync(f"({ACTIVATE})({cherry_id!r}, {agent_id!r})"))
    rec["activate"] = {k: v for k, v in act.items() if k != "apiKey"}
    api_port, api_key = act.get("apiPort"), act.get("apiKey")
    time.sleep(2)
    rec["selftest_activate"] = {"active_ok": act.get("active_after") == cherry_id,
                                "core_exists": sid in core_ids,
                                "api_cfg": bool(api_port and api_key)}
    if not rec["selftest_activate"]["active_ok"]:
        rec["verdict"] = "当前不可判定：CDP 激活未成立（器械自检不过）"
        _save(rec, run)
        return
    cdp_eval_sync(CLICK_SESSIONS_TAB)
    time.sleep(2)

    # ---- 2) 基线 ----
    rec["baseline"] = {
        "db_row": db_row_for_kernel(sid),
        "api_children": api_children_count(api_port, api_key, agent_id, cherry_id),
        "deleg_dom": deleg_count_dom(),
        "deleg_zone": deleg_zone_dom(),
    }
    size0 = log_size()
    t0 = now_ms()

    # ---- 3) 桥接注入（OB-8：提示词走桥接 prompt 通路）----
    prompt = (
        "请使用 task 工具发起一次子代理委派，参数：description='f13-b8-d1-f6g-" + run + "'、"
        f"prompt='只回复这一行文本：{marker}，不要做其他任何事'、subagent_type='eureka'。"
        "task 工具返回后，原样引用其返回内容（不要改写）。"
    )
    rec["prompt"] = prompt
    code, body = brg_post(f"/api/session/{sid}/prompt",
                          {"prompt": {"text": prompt}, "agent": "eureka"}, timeout=60)
    rec["inject"] = {"http": code, "body": str(body)[:200], "t0": t0}

    # ---- 4) 轮询窗：ask 即答 + 子会话出生 + 登记行首见采样 ----
    asks, seen_rids = [], set()
    child_reg_first_seen = {}
    polls = []
    deadline = time.time() + 300
    parent_done = False
    while time.time() < deadline:
        try:
            for line in log_new_rows(size0):
                m = ASK_RE.search(line)
                if m and m.group(2) == "task" and m.group(1) not in seen_rids:
                    seen_rids.add(m.group(1))
                    rc, rb = core_permission_reply(m.group(1), "once", f"f13 B8 D1 面1 {run} 批准 task 委派")
                    asks.append({"rid": m.group(1), "reply_http": rc, "ts": now_ms()})
        except Exception as e:
            asks.append({"err": str(e)[:120]})
        size0 = log_size()
        ch = core_children_of(sid, t0)
        polls.append({"ts": now_ms(), "kids": [c["id"] for c in ch]})
        for c in ch:
            if c["id"] not in child_reg_first_seen:
                row = db_row_for_kernel(c["id"])
                if row:
                    child_reg_first_seen[c["id"]] = {
                        "t_s": round((now_ms() - t0) / 1000, 1),
                        "child_created_s": round((c["created"] - t0) / 1000, 1),
                        "row": row}
        if ch and parent_done:
            break
        try:
            if not parent_done and is_done(new_msgs(messages(sid), t0)):
                parent_done = True
                rec["parent_done_s"] = round((now_ms() - t0) / 1000, 1)
        except Exception:
            pass
        if parent_done and ch:
            break
        time.sleep(1.5)
    rec["asks"] = asks
    children = core_children_of(sid, t0)
    rec["children"] = children
    rec["child_reg_first_seen"] = child_reg_first_seen

    # 子会话 marker 回传核验（回合语义完整）
    rec["child_marker"] = {}
    for c in children:
        try:
            blob = " ".join((p.get("text") or "") for m in messages(c["id"]) for p in m.get("parts", [])
                            if p.get("type") == "text")
            rec["child_marker"][c["id"]] = marker in blob
        except Exception:
            rec["child_marker"][c["id"]] = None

    # ---- 5) 面1 判据：登记行等值/结构 ----
    parent_row = db_row_for_kernel(sid)
    parent_cherry = (parent_row or {}).get("cherry_id")
    f1_items = {}
    for c in children:
        row = db_row_for_kernel(c["id"])
        f1_items[c["id"]] = {
            "registered": row is not None,
            "source_delegation": (row or {}).get("source") == "delegation",
            "parent_anchor_ok": (row or {}).get("parent_session_id") == parent_cherry,
            "anchor_at_first_sight": (child_reg_first_seen.get(c["id"], {}).get("row") or {}).get("parent_session_id"),
            "agent_session_id_equal": (row or {}).get("agent_session_id") == c["id"],
            "row": row,
        }
    rec["face1_items"] = f1_items

    # ---- 6) 面2 判据：数据面 + DOM 差分 ----
    time.sleep(4)  # 稳定窗
    rec["face2_after_auto"] = {
        "api_children": api_children_count(api_port, api_key, agent_id, cherry_id),
        "deleg_dom": deleg_count_dom(),
        "deleg_zone": deleg_zone_dom(),
    }
    # 强制重挂载档（useChildSessions 仅 mount/事件重拉——观测镜像登记是否被自动呈现）
    cdp_eval_sync("location.hash = '#/home'")
    time.sleep(2)
    cdp_eval_sync("location.hash = '#/agents'")
    time.sleep(3)
    act2 = json.loads(cdp_eval_sync(f"({ACTIVATE})({cherry_id!r}, {agent_id!r})"))
    cdp_eval_sync(CLICK_SESSIONS_TAB)
    time.sleep(3)
    rec["face2_after_remount"] = {
        "reactivate": {k: v for k, v in act2.items() if k != "apiKey"},
        "api_children": api_children_count(api_port, api_key, agent_id, cherry_id),
        "deleg_dom": deleg_count_dom(),
        "deleg_zone": deleg_zone_dom(),
    }
    b = rec["baseline"]
    a_auto = rec["face2_after_auto"]
    a_rm = rec["face2_after_remount"]
    rec["face2_diff"] = {
        "api_children_delta": (a_rm["api_children"].get("n") or 0) - (b["api_children"].get("n") or 0),
        "deleg_dom_before": b["deleg_dom"], "deleg_dom_auto": a_auto["deleg_dom"],
        "deleg_dom_remount": a_rm["deleg_dom"],
        "deleg_zone_auto_found": (a_auto["deleg_zone"] or {}).get("found"),
        "deleg_zone_remount": a_rm["deleg_zone"],
    }

    # ---- 7) 判据归并 ----
    f1_all = list(f1_items.values())
    rec["verdict_items"] = {
        "面1:子会话出生(≥1)": len(children) >= 1,
        "面1:登记行存在(全部)": bool(f1_all) and all(x["registered"] for x in f1_all),
        "面1:source=delegation(全部)": bool(f1_all) and all(x["source_delegation"] for x in f1_all),
        "面1:parent锚点正确(全部)": bool(f1_all) and all(x["parent_anchor_ok"] for x in f1_all),
        "面1:agent_session_id等值(全部)": bool(f1_all) and all(x["agent_session_id_equal"] for x in f1_all),
        "面1:子marker回传": any(rec["child_marker"].values()),
        "面2:数据面差分≥+1": rec["face2_diff"]["api_children_delta"] >= 1,
        "面2:DOM结构化呈现(auto)": _deleg_present(a_auto["deleg_dom"], a_auto["deleg_zone"]),
        "面2:DOM结构化呈现(remount)": _deleg_present(a_rm["deleg_dom"], a_rm["deleg_zone"]),
    }
    rec["verdict"] = ("GREEN" if all(v for k, v in rec["verdict_items"].items()
                                     if not k.startswith("面2:DOM结构化呈现(auto)"))
                      else "部分红——见 verdict_items")
    _save(rec, run)
    print(json.dumps(rec["verdict_items"], ensure_ascii=False, indent=1))
    print("children:", [c["id"] for c in children])
    print("face2_diff:", json.dumps(rec["face2_diff"], ensure_ascii=False, default=str)[:600])


def _deleg_present(dom, zone):
    """委派区结构化呈现判据：组标题/条目或 SubagentBlock 任一在场。"""
    d = dom or {}
    z = zone or {}
    return bool(d.get("subBlocks")) or bool(d.get("groupTitles")) or bool(
        z.get("found") and (z.get("items") or []))


def _save(rec, run):
    for sub in ("face1_f6g", "face2_f5"):
        os.makedirs(os.path.join(EV, sub), exist_ok=True)
        with open(os.path.join(EV, sub, f"{run}.json"), "w", encoding="utf-8") as f:
            json.dump(rec, f, ensure_ascii=False, indent=1, default=str)
    print("saved:", EV + f"/face1_f6g,{ 'face2_f5' }/{run}.json")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "r1")
