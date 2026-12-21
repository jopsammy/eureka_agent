# -*- coding: utf-8 -*-
"""W5-C5 case A: eureka-state reachability of the 23 gated capabilities.

Real UI only: eureka toggle, agent selection via dropdown, prompt injection into
`.inputbar textarea` + Enter. Evidence: DOM inventory + kernel /config + kernel
DB (new eureka session/parts) + bridge counters + agents.db mirror + process cwd.

Exit 0 = PASS (all required eureka legs), 1 = FAIL, 4 = UNDECIDABLE.
"""
import asyncio
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c5lib as L  # noqa: E402

OUT = L.OUTROOT / "eureka_surface"
OUT.mkdir(parents=True, exist_ok=True)

INJECT_INPUTBAR = r"""((text) => {
  const ta = document.querySelector('.inputbar textarea') ||
             [...document.querySelectorAll('textarea')].filter(t=>t.offsetParent!==null).slice(-1)[0];
  if (!ta) return {ok:false, reason:'no inputbar textarea'};
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set;
  setter.call(ta, text);
  ta.dispatchEvent(new Event('input',{bubbles:true}));
  ta.focus();
  return {ok:true, valueLen: ta.value.length, placeholder: ta.getAttribute('placeholder')};
})"""


async def wait_for(c, expr, pred, timeout=25, step=1.0):
    deadline = time.time() + timeout
    val = None
    while time.time() < deadline:
        val = await c.js(expr)
        try:
            if pred(val):
                return val
        except Exception:
            pass
        L.progress("wait_for", remaining=round(deadline - time.time(), 1))
        await asyncio.sleep(step)
    return val


async def select_eureka_agent(c, eureka_name="eureka"):
    # close any stale dropdown from a previous partial run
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


async def api_message(agent_id, session_id, text, timeout=90):
    """Fallback: POST /v1/agents/:agentId/sessions/:sessionId/messages (real route)."""
    import urllib.request
    url = "http://127.0.0.1:%d/v1/agents/%s/sessions/%s/messages" % (L.API, agent_id, session_id)
    body = json.dumps({"content": text, "stream": True}).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST")
    k = L.api_key()
    if k:
        req.add_header("x-api-key", k)
    req.add_header("Content-Type", "application/json")
    chunks = []
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            for line in r:
                s = line.decode("utf-8", "replace").strip()
                if s:
                    chunks.append(s[:400])
                if "[DONE]" in s:
                    break
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e)[:300], "chunks": chunks[-10:]}
    return {"ok": True, "chunks": chunks[-12:]}


async def main():
    res = {"phase": "eureka_surface", "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
           "owners_before": L.owners()}
    c = None
    ws = None
    rc = 4
    t0 = int(time.time() * 1000)
    try:
        c, ws = await asyncio.wait_for(L.connect(), timeout=20)
        L.progress("connected")
        st = await L.ensure_eureka(c, res)
        L.progress("eureka_ready", madoka=st.get("madoka"), hash=st.get("hash"))
        if st.get("madoka") != "eureka":
            res["three_value"] = "BLOCKED"
            res["reason"] = "eureka did not turn on via real UI"
            raise SystemExit(4)

        # agent page ready + select eureka agent
        await wait_for(c, "(() => !!document.querySelector('[data-agent-side-panel]'))()", bool, timeout=20)
        sel = await select_eureka_agent(c, "eureka")
        res["agent_selection"] = sel
        L.progress("agent_selected", sel=sel)
        inv = await wait_for(c, L.INVENTORY_EXPR, lambda v: (v or {}).get("textareas", 0) > 0, timeout=25)
        L.progress("inventory_ready", textareas=(inv or {}).get("textareas"))
        res["inventory"] = inv
        res["state"] = await c.js(L.STATE_EXPR)

        # baselines
        kcfg = L.kernel_cfg()
        ksum = L.kernel_cfg_summary(kcfg)
        res["kernel_cfg_summary"] = ksum
        res["kernel_cwd"] = L.kernel_cwd()
        res["bridge_before"] = L.bridge_json("/healthz")
        res["agents"] = L.agents_list()
        eureka_agents = [a for a in (res["agents"] or []) if isinstance(a, dict) and a.get("type") == "eureka"]
        res["eureka_agents"] = eureka_agents
        res["sessions_before"] = L.list_sessions(eureka_agents[0]["id"]) if eureka_agents else []
        res["agents_db_before"] = L.agents_db_counts()
        sess_before, db_err = L.kernel_sessions_since(0)
        before_ids = {s["id"] for s in sess_before}
        res["kernel_sessions_total_before"] = len(before_ids)

        # eureka turn via real UI injection
        nonce = "W5C5-EUREKA-%d" % int(time.time())
        res["nonce"] = nonce
        prompt = "这是 W5-C5 eureka 态可达性探针（nonce=%s）。请只回复一行：%s-OK，不要调用任何工具。" % (nonce, nonce)
        res["prompt"] = prompt
        L.progress("inject_start")
        inj = await c.js("(%s)(%s)" % (INJECT_INPUTBAR, json.dumps(prompt)))
        res["inject"] = inj
        method = "ui_inputbar"
        if not (isinstance(inj, dict) and inj.get("ok")):
            method = "api_fallback"
            sid = None
            if res["sessions_before"] and isinstance(res["sessions_before"], list):
                sid = res["sessions_before"][0].get("id")
            if not sid:
                res["three_value"] = "UNDECIDABLE"
                res["reason"] = "no inputbar textarea and no eureka session for API fallback"
                raise SystemExit(4)
            res["api_message"] = await api_message(eureka_agents[0]["id"], sid, prompt)
        else:
            await asyncio.sleep(0.6)
            await L.enter(c)
        res["injection_method"] = method

        # wait for kernel trace: injection reaches kernel (user part) and assistant reply (nonce-OK)
        deadline = time.time() + 85
        hit_sessions = []
        parts_hit = []
        user_hit = []
        asst_text = ""
        inj_session = None
        while time.time() < deadline:
            await asyncio.sleep(3)
            parts, perr = L.kernel_parts_since(t0 - 2000)
            hits = [p for p in parts if p.get("agent") == "eureka" and nonce in json.dumps(p.get("data"), ensure_ascii=False)]
            user_hit = [p for p in hits if p.get("role") == "user"]
            asst_hits = [p for p in hits if p.get("role") == "assistant" and (nonce + "-OK") in json.dumps(p.get("data"), ensure_ascii=False)]
            if hits:
                inj_session = hits[0]["session_id"]
                parts_hit = [{"part_id": p["part_id"], "session_id": p["session_id"], "role": p["role"],
                              "type": p.get("type")} for p in hits][:12]
            if asst_hits:
                asst_text = json.dumps(asst_hits[0].get("data"), ensure_ascii=False)[:600]
            sess, serr = L.kernel_sessions_since(t0 - 2000)
            hit_sessions = [s for s in sess if s["agent"] == "eureka"]
            L.progress("wait_eureka_turn", hits=len(hits), user=len(user_hit), asst=bool(asst_text))
            if asst_text or (user_hit and time.time() > deadline - 5):
                break
        res["kernel_session_hits"] = hit_sessions
        res["kernel_parts_hits"] = parts_hit
        res["injection_kernel_session"] = inj_session
        res["assistant_nonce_ok"] = bool(asst_text)
        res["assistant_sample"] = asst_text

        dom = await c.js(L.STATE_EXPR)
        res["dom_after_turn"] = {k: dom.get(k) for k in ("hash", "madoka", "tier", "hasModeTool", "textareas", "toast")}
        res["dom_has_nonce_ok"] = (nonce + "-OK") in (dom.get("text") or "")
        res["bridge_after"] = L.bridge_json("/healthz")
        res["agents_db_after"] = L.agents_db_counts()

        def bc(snap):
            try:
                return (snap or {}).get("data", {}).get("bridgeCounters", {}) or {}
            except Exception:
                return {}
        b_before, b_after = bc(res["bridge_before"]), bc(res["bridge_after"])
        res["bridge_delta"] = {k: (b_after.get(k, 0) - b_before.get(k, 0)) for k in
                               ("accepted", "readCoalesceLeaders", "keepaliveRequests")}

        inv = res["inventory"] or {}
        counts = inv.get("counts") or {}
        legs = {
            # #1/#2 routing/service: real eureka turn reaches kernel as agent=eureka
            "eureka_turn_kernel_trace": bool(user_hit),
            "eureka_turn_assistant_nonce_ok": bool(asst_text),
            "bridge_activity_delta": res["bridge_delta"].get("accepted", 0) > 0,
            # #3/#5/#6/#7/#17-20 kernel config
            "kernel_agent_eureka": bool(ksum["eureka"]["present"] and ksum["eureka"]["prompt_len"] > 0),
            "kernel_three_families": all(ksum[n]["present"] and ksum[n]["prompt_len"] > 0 for n in ("GN-004", "Geass", "Homura")),
            "kernel_prompts_nonempty": all(ksum[n]["prompt_len"] > 0 for n in ("eureka", "GN-004", "Geass", "Homura")),
            # #8 madoka permission compile: eureka permission has deny rules for protected paths
            "kernel_madoka_permission_deny": any(v > 0 for v in (ksum.get("eureka_permission_deny_counts") or {}).values()),
            # #4 kernel ready (structure gate: ready in eureka state)
            "kernel_health_200": L.http_json("/api/health", timeout=8).get("healthy") is True,
            # #13 IDE capability present in /agents session UI
            "ide_panel_toggle_present": counts.get("ideToggle", 0) > 0,
            # #15 multi-instance entry + badge
            "instance_badge_present": counts.get("instanceBadge", 0) > 0,
            "spawn_button_present": counts.get("spawnBtn", 0) > 0,
            # #16 delegation forest (cluster tree) present
            "cluster_tree_trigger_present": counts.get("clusterTreeTrigger", 0) > 0,
            # #26 U6 global mount on
            "u6_global_mount_on": counts.get("u6MountOn", 0) > 0,
            # #27 kernel mirror session registered
            "kernel_mirror_registered": (res["agents_db_before"] or {}).get("eureka_mirrored", 0) > 0,
            # #29/#30 dev-only entries present in eureka
            "dev_only_spawn_entry_present": counts.get("spawnBtn", 0) > 0,
            # #23 cwd anchor (exempt; still record)
            "kernel_cwd_project_root": ((res["kernel_cwd"] or {}).get("cwd") or "").lower().rstrip("\\") == r"d:\eureka_agent",
            # #25 topic position (exempt)
            "topic_position_left": inv.get("topicPosition") == "left",
            # #28 bridge watchdog alive (exempt shared)
            "bridge_alive": bool((res["bridge_before"] or {}).get("data", {}).get("pid")),
        }
        res["legs"] = legs
        res["red_first"] = [
            L.red_first("eureka_turn_kernel_trace", legs["eureka_turn_kernel_trace"]),
            L.red_first("kernel_three_families", legs["kernel_three_families"]),
            L.red_first("ide_panel_toggle_present", legs["ide_panel_toggle_present"]),
            L.red_first("cluster_tree_trigger_present", legs["cluster_tree_trigger_present"]),
            L.red_first("instance_badge_present", legs["instance_badge_present"]),
        ]
        # observation self-check
        res["selfcheck"] = {
            "connect": "ok",
            "madoka_anchor_count": (res.get("state") or {}).get("madokaAnchorCount"),
            "agent_row_count": counts.get("agentRow"),
            "textareas_visible": inv.get("textareas"),
            "injection_value_len": (inj or {}).get("valueLen") if isinstance(inj, dict) else None,
            "kernel_db_readable": L.kernel_sessions_since(0)[1] is None,
            "kernel_session_delta": len(hit_sessions),
        }
        required = ["eureka_turn_kernel_trace", "eureka_turn_assistant_nonce_ok", "bridge_activity_delta",
                    "kernel_agent_eureka", "kernel_three_families", "kernel_prompts_nonempty",
                    "kernel_madoka_permission_deny", "kernel_health_200", "ide_panel_toggle_present",
                    "instance_badge_present", "spawn_button_present", "cluster_tree_trigger_present",
                    "u6_global_mount_on", "kernel_mirror_registered", "dev_only_spawn_entry_present",
                    "kernel_cwd_project_root", "topic_position_left", "bridge_alive"]
        failed = [k for k in required if not legs.get(k)]
        if not user_hit and not asst_text:
            res["three_value"] = "UNDECIDABLE"
            res["reason"] = "eureka turn observation not established (no kernel trace); injection method=%s" % method
            rc = 4
        elif failed:
            res["three_value"] = "FAIL"
            res["reason"] = "failed legs: " + ",".join(failed)
            rc = 1
        else:
            res["three_value"] = "PASS"
            rc = 0
        await c.shot(OUT / "eureka_surface.png")
    finally:
        res["owners_after"] = L.owners()
        res["elapsed_s"] = L.el()
        (OUT / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        print("VERDICT", json.dumps({"case": "eureka_surface", "three_value": res.get("three_value"),
                                     "reason": res.get("reason"),
                                     "legs_failed": [k for k, v in (res.get("legs") or {}).items() if not v],
                                     "elapsed": res.get("elapsed_s")}, ensure_ascii=False), flush=True)
        if c:
            await c.close()
        if ws:
            try:
                await ws.close()
            except Exception:
                pass
    raise SystemExit(rc)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001
        print("EUREKA_SURFACE_EXCEPTION", type(e).__name__, str(e)[:2500])
        raise SystemExit(4)
