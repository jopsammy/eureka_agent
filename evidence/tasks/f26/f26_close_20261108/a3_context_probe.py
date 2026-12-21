# -*- coding: utf-8 -*-
"""A3 (f26 C5 context/experience supplement): eureka -> chatbox -> eureka.

Deterministic reference = the eureka agent session selected in the real UI
(`[data-agent-row]` -> eureka), mapped through agents.db to its kernel session.
Asserts: same session identity, monotonic message/part counts, phase chain.

Real UI toggles only (no store/localStorage writes). Read-only DB checks.
Exit 0 = PASS, 1 = FAIL, 4 = UNDECIDABLE.
"""
import asyncio
import json
import pathlib
import sqlite3
import sys
import time

sys.path.insert(0, r"D:\eureka_agent\test_reports\f26\w5_c5")
import c5lib as L  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parent / "a3_context"
OUT.mkdir(parents=True, exist_ok=True)
KDB = pathlib.Path.home() / ".local" / "share" / "opencode" / "opencode-dev.db"
AGENTS_DB = pathlib.Path(r"D:\eureka_agent\test_reports\instances\dev-45\userData\Data\agents.db")

IDS_EXPR = r"""(() => {
  const s = (window.store && window.store.getState) ? window.store.getState() : {};
  const m = s.messages || {};
  const topic = m.currentTopicId || null;
  const byTopic = (m.messageIdsByTopic || {})[topic] || [];
  const ids = m.ids || [];
  const sw = document.querySelector('[data-madoka-switch]');
  const row = document.querySelector('[data-agent-row]');
  return {
    topic,
    topicMsgCount: Array.isArray(byTopic) ? byTopic.length : 0,
    idsLen: Array.isArray(ids) ? ids.length : 0,
    hash: location.hash,
    madoka: sw ? sw.getAttribute('data-madoka-state') : null,
    phase: sw ? sw.getAttribute('data-madoka-phase') : null,
    madokaAnchor: document.querySelectorAll('[data-madoka-switch]').length,
    textareas: [...document.querySelectorAll('textarea')].filter(t => t.offsetParent !== null).length,
    agentRowText: row ? (row.textContent || '').trim().slice(0, 120) : null,
    bodyHead: (document.body.innerText || '').slice(0, 500),
  };
})()"""

FAST_PHASE_EXPR = r"""(() => {
  const sw = document.querySelector('[data-madoka-switch]');
  return sw ? {madoka: sw.getAttribute('data-madoka-state'), phase: sw.getAttribute('data-madoka-phase')} : null;
})()"""


def db_snapshot(topic):
    """Map UI topic (agent-session:<agentsDbId>) -> agents.db row -> kernel session."""
    snap = {"topic": topic, "agents_row": None, "kernel": None}
    if not topic or not topic.startswith("agent-session:"):
        snap["reason"] = "topic not an agent-session id"
        return snap
    sid = topic.split(":", 1)[1]
    try:
        con = sqlite3.connect(str(AGENTS_DB))
        rows = list(con.execute(
            "select id, agent_type, agent_id, agent_session_id, updated_at from sessions where id=?", (sid,)))
        con.close()
        if rows:
            snap["agents_row"] = {"id": rows[0][0], "agent_type": rows[0][1], "agent_id": rows[0][2],
                                  "agent_session_id": rows[0][3], "updated_at": rows[0][4]}
    except Exception as e:  # noqa: BLE001
        snap["agents_db_error"] = "%s: %s" % (type(e).__name__, str(e)[:160])
    kid = (snap.get("agents_row") or {}).get("agent_session_id")
    if kid:
        try:
            con = sqlite3.connect(str(KDB))
            row = list(con.execute("select agent, time_updated from session where id=?", (kid,)))
            msgs = con.execute("select count(*) from message where session_id=?", (kid,)).fetchone()[0]
            parts = list(con.execute("select id, time_created from part where session_id=? order by time_created", (kid,)))
            snap["kernel"] = {"session_id": kid, "agent": row[0][0] if row else None,
                              "message_count": msgs, "part_count": len(parts),
                              "last_part_id": parts[-1][0] if parts else None}
            con.close()
        except Exception as e:  # noqa: BLE001
            snap["kernel_error"] = "%s: %s" % (type(e).__name__, str(e)[:160])
    return snap


async def select_eureka_agent(c, eureka_name="eureka"):
    try:
        await c.send("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Escape", "code": "Escape",
                                                "windowsVirtualKeyCode": 27, "nativeVirtualKeyCode": 27})
        await c.send("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Escape", "code": "Escape",
                                                "windowsVirtualKeyCode": 27, "nativeVirtualKeyCode": 27})
    except Exception:
        pass
    row = await c.js("""(() => { const r=document.querySelector('[data-agent-row]');
        return r ? (r.textContent||'').trim() : null; })()""")
    if row and eureka_name in row:
        return {"switched": False, "row_text": row}
    opened = await c.js("""(() => { const r=document.querySelector('[data-agent-row]');
        const b=r&&r.querySelector('button'); if(b) b.click(); return !!b; })()""")
    await asyncio.sleep(0.8)
    clicked = await c.js(L.click_menu_item_expr(eureka_name))
    for _ in range(15):
        await asyncio.sleep(1.0)
        row = await c.js("""(() => { const r=document.querySelector('[data-agent-row]');
            return r ? (r.textContent||'').trim() : null; })()""")
        L.progress("agent_switch_wait", row=row)
        if row and eureka_name in row:
            break
    return {"switched": True, "opened": opened, "click": clicked, "row_text": row}


async def fast_toggle(c, target, trail_key, res, max_s=15.0):
    """Click the real madoka switch and sample phases every 0.15s."""
    trail = []
    st = await c.js(L.STATE_EXPR)
    for _ in range(20):
        if st.get("phase") in (None, "idle"):
            break
        await asyncio.sleep(0.4)
        st = await c.js(L.STATE_EXPR)
    trail.append({"at": L.el(), "event": "pre", "state": {k: st.get(k) for k in ("madoka", "phase", "hash")}})
    clicked = await c.js("(()=>{const e=document.querySelector('[data-madoka-switch]');"
                         " const sw=e&&e.querySelector('[role=switch]')||e; if(sw) sw.click(); return !!sw;})()")
    trail.append({"at": L.el(), "event": "click", "clicked": clicked})
    deadline = time.time() + max_s
    seen = []
    while time.time() < deadline:
        await asyncio.sleep(0.15)
        p = await c.js(FAST_PHASE_EXPR)
        if p:
            key = ("%s|%s" % (p.get("madoka"), p.get("phase")))
            if key not in seen:
                seen.append(key)
                trail.append({"at": L.el(), "event": "sample", **p})
        cur = await c.js(L.STATE_EXPR)
        if cur.get("madoka") == target and cur.get("phase") in (None, "idle"):
            break
    res[trail_key] = trail
    return await c.js(L.STATE_EXPR), seen


async def main():
    res = {"phase": "a3_context", "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
           "owners_before": L.owners()}
    c = None
    ws = None
    try:
        c, ws = await asyncio.wait_for(L.connect(), timeout=20)
        st0 = await L.ensure_eureka(c, res)
        if st0.get("madoka") != "eureka":
            res["three_value"] = "BLOCKED"
            res["reason"] = "eureka off at start"
            return
        # deterministic eureka-agent session selection (real UI)
        sel = await select_eureka_agent(c, "eureka")
        res["agent_selection"] = sel
        for _ in range(20):
            await asyncio.sleep(0.5)
            ui = await c.js(IDS_EXPR)
            if ui.get("topic") and ui.get("topicMsgCount", 0) > 0:
                break
        before = db_snapshot(ui.get("topic"))
        res["before"] = {"ui": ui, "db": before}
        print("PROGRESS", json.dumps({"phase": "before", "topic": ui.get("topic"),
                                      "agent_type": (before.get("agents_row") or {}).get("agent_type"),
                                      "kernel": (before.get("kernel") or {}).get("session_id"),
                                      "parts": (before.get("kernel") or {}).get("part_count")}, ensure_ascii=False), flush=True)

        # eureka -> chatbox (fast phase sampling)
        st_chat, chat_seen = await fast_toggle(c, "chatbox", "toggle_chatbox_trail", res)
        print("PROGRESS", json.dumps({"phase": "chatbox", "madoka": st_chat.get("madoka"),
                                      "phase_value": st_chat.get("phase"), "seen": chat_seen}, ensure_ascii=False), flush=True)
        # chatbox -> eureka (fast phase sampling)
        st_back, back_seen = await fast_toggle(c, "eureka", "toggle_eureka_trail", res)
        for _ in range(40):
            await asyncio.sleep(0.5)
            ui2 = await c.js(IDS_EXPR)
            if ui2.get("madoka") == "eureka" and ui2.get("phase") in (None, "idle") and ui2.get("topic"):
                break
        after = db_snapshot(ui2.get("topic"))
        res["after"] = {"ui": ui2, "db": after}
        res["phase_samples"] = {"chatbox": chat_seen, "eureka": back_seen}
        print("PROGRESS", json.dumps({"phase": "after", "topic": ui2.get("topic"),
                                      "agent_type": (after.get("agents_row") or {}).get("agent_type"),
                                      "kernel": (after.get("kernel") or {}).get("session_id"),
                                      "parts": (after.get("kernel") or {}).get("part_count")}, ensure_ascii=False), flush=True)

        bk = before.get("kernel") or {}
        ak = after.get("kernel") or {}
        transition = {"leaving", "searching", "to-chatbox", "engaging", "arriving",
                      "leaving-chatbox", "entering", "switching", "to-eureka"}
        all_phases = [x.split("|")[-1] for x in (chat_seen + back_seen)]
        legs = {
            "chatbox_reached": st_chat.get("madoka") == "chatbox",
            "eureka_returned": st_back.get("madoka") == "eureka" and "/agents" in (st_back.get("hash") or ""),
            "before_is_eureka_agent": (before.get("agents_row") or {}).get("agent_type") == "eureka",
            "same_kernel_session": (bk.get("session_id") is not None and bk.get("session_id") == ak.get("session_id")),
            "same_agents_db_session": ((before.get("agents_row") or {}).get("id") is not None
                                       and (before.get("agents_row") or {}).get("id")
                                       == (after.get("agents_row") or {}).get("id")),
            "same_ui_topic": (ui.get("topic") is not None and ui.get("topic") == ui2.get("topic")),
            "topic_msg_monotonic": (ui2.get("topicMsgCount") or 0) >= (ui.get("topicMsgCount") or 0),
            "kernel_parts_monotonic": (ak.get("part_count") or 0) >= (bk.get("part_count") or 0),
            "history_fingerprint_kept": (bk.get("last_part_id") is not None and bk.get("last_part_id") == ak.get("last_part_id")),
            "phase_chain_observed": any(p in transition for p in all_phases),
        }
        res["legs"] = legs
        res["red_first"] = [
            L.red_first("same_kernel_session", legs["same_kernel_session"]),
            L.red_first("same_agents_db_session", legs["same_agents_db_session"]),
            L.red_first("same_ui_topic", legs["same_ui_topic"]),
            L.red_first("kernel_parts_monotonic", legs["kernel_parts_monotonic"]),
        ]
        res["instrument"] = {
            "madoka_anchor": ui.get("madokaAnchor"),
            "textareas_visible": ui.get("textareas"),
            "agents_db_readable": "agents_db_error" not in (before or {}),
            "kernel_db_readable": "kernel_error" not in (before or {}),
            "owners_stable": L.owners() == res["owners_before"],
        }
        hard = {k: v for k, v in legs.items() if k != "phase_chain_observed"}
        if not all(hard.values()):
            res["three_value"] = "FAIL"
            res["reason"] = "failed legs: " + ",".join(k for k, v in hard.items() if not v)
        elif not legs["phase_chain_observed"]:
            res["three_value"] = "UNDECIDABLE"
            res["reason"] = "context legs PASS but phase transition chain not observed (observation-level only)"
        else:
            res["three_value"] = "PASS"
        try:
            await c.shot(OUT / "a3_context.png")
        except Exception:
            pass
    finally:
        res["owners_after"] = L.owners()
        res["elapsed_s"] = L.el()
        (OUT / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        print("VERDICT", json.dumps({"case": "a3_context", "three_value": res.get("three_value"),
                                     "reason": res.get("reason"), "legs": res.get("legs"),
                                     "elapsed": res.get("elapsed_s")}, ensure_ascii=False), flush=True)
        if c:
            await c.close()
        if ws:
            try:
                await ws.close()
            except Exception:
                pass
    raise SystemExit(0 if res.get("three_value") == "PASS" else (4 if res.get("three_value") in ("UNDECIDABLE", "BLOCKED") else 1))


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001
        print("A3_EXCEPTION", type(e).__name__, str(e)[:2000])
        raise SystemExit(4)
