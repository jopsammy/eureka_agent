# -*- coding: utf-8 -*-
"""W5-C5 case B: chatbox-state unreachability of eureka-specific surfaces.

Real UI toggle to chatbox; real normal-chat prompt injection; real API attempt to
route a message to the eureka agent (must be gated). Evidence: DOM inventory,
kernel /config, kernel DB deltas, bridge counters, agents.db eureka session count,
main-process log for MadokaInactiveError.

Exit 0 = PASS (chatbox unreachable + chat still usable), 1 = FAIL (still reachable),
4 = BLOCKED/UNDECIDABLE (chat reply not established / provider etc).
"""
import asyncio
import json
import os
import pathlib
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c5lib as L  # noqa: E402

OUT = L.OUTROOT / "chatbox_surface"
OUT.mkdir(parents=True, exist_ok=True)
LOGDIR = L.DEVROOT / "userData" / "logs"

INJECT_HOME = r"""((text) => {
  const tas=[...document.querySelectorAll('textarea')].filter(t=>t.offsetParent!==null);
  const ta = tas.find(t=>/输入消息|Enter|message|Send|发送/i.test(t.getAttribute('placeholder')||'')) || tas[0];
  if (!ta) return {ok:false, reason:'no textarea'};
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set;
  setter.call(ta, text);
  ta.dispatchEvent(new Event('input',{bubbles:true}));
  ta.focus();
  return {ok:true, valueLen: ta.value.length, placeholder: ta.getAttribute('placeholder')};
})"""


def recent_log_madoka_since(ts_ms):
    hits = []
    if not LOGDIR.exists():
        return hits
    for f in LOGDIR.rglob("*.log"):
        try:
            if f.stat().st_mtime * 1000 < ts_ms - 5000:
                continue
            for line in f.read_text(encoding="utf-8", errors="replace").splitlines()[-4000:]:
                if "MadokaInactiveError" in line or "madoka 未生效" in line or "madoka_inactive" in line:
                    hits.append({"file": str(f), "line": line[:300]})
        except Exception:
            pass
    return hits[-8:]


def post_message_expect_gate(agent_id, session_id, text, timeout=40):
    url = "http://127.0.0.1:%d/v1/agents/%s/sessions/%s/messages" % (L.API, agent_id, session_id)
    body = json.dumps({"content": text, "stream": True}).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST")
    k = L.api_key()
    if k:
        req.add_header("x-api-key", k)
    req.add_header("Content-Type", "application/json")
    chunks, err = [], None
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            for line in r:
                s = line.decode("utf-8", "replace").strip()
                if s:
                    chunks.append(s[:400])
                if "[DONE]" in s or ("\"type\":\"error\"" in s):
                    break
    except Exception as e:  # noqa: BLE001
        err = str(e)[:300]
    joined = "\n".join(chunks)
    return {"ok": True, "chunks": chunks[-10:], "error": err,
            "sse_error": ("\"type\":\"error\"" in joined) or ("internal_error" in joined)}


async def main():
    res = {"phase": "chatbox_surface", "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
           "owners_before": L.owners()}
    c = None
    ws = None
    rc = 4
    t0 = int(time.time() * 1000)
    try:
        c, ws = await asyncio.wait_for(L.connect(), timeout=20)
        L.progress("connected")
        # ensure eureka first (so toggling OFF is a real UI transition and main gate is set)
        await L.ensure_eureka(c, res)
        L.progress("eureka_ready")
        st = await L.ensure_chatbox(c, res)
        L.progress("chatbox_ready", madoka=st.get("madoka"), hash=st.get("hash"))
        if st.get("madoka") != "chatbox":
            res["three_value"] = "BLOCKED"
            res["reason"] = "chatbox transition not established"
            raise SystemExit(4)
        res["state_chatbox"] = {k: st.get(k) for k in ("madoka", "phase", "tier", "hash", "madokaEnabled", "topicPosition")}

        # baseline (before chat turn)
        inv_pre = await c.js(L.INVENTORY_EXPR)
        res["inventory_before"] = inv_pre
        ksum = L.kernel_cfg_summary(L.kernel_cfg())
        res["kernel_cfg_summary"] = ksum
        res["kernel_cwd"] = L.kernel_cwd()
        res["bridge_before"] = L.bridge_json("/healthz")
        res["agents_db_before"] = L.agents_db_counts()
        res["owners_bridge_before"] = L.owners()
        eureka_agents = [a for a in (L.agents_list() or []) if isinstance(a, dict) and a.get("type") == "eureka"]
        res["eureka_agents"] = eureka_agents
        sessions = L.list_sessions(eureka_agents[0]["id"]) if eureka_agents else []
        res["eureka_sessions"] = sessions

        # 1) route guard: ask for /agents while chatbox
        await c.js("(() => { location.hash='#/agents'; return location.hash; })()")
        await asyncio.sleep(3.0)
        inv_redirect = await c.js(L.INVENTORY_EXPR)
        res["inventory_after_agents_nav"] = inv_redirect
        res["route_hash_after_nav"] = inv_redirect.get("hash")

        # 2) normal chat still usable: go home + real UI prompt injection
        await c.js("(() => { if(location.hash!=='#/') location.hash='#/'; return location.hash; })()")
        await asyncio.sleep(2.0)
        nonce = "W5C5-CHAT-%d" % int(time.time())
        res["nonce"] = nonce
        prompt = "这是 W5-C5 chatbox 态探针（nonce=%s）。请只回复一行：%s-OK。" % (nonce, nonce)
        res["prompt"] = prompt
        inj = await c.js("(%s)(%s)" % (INJECT_HOME, json.dumps(prompt)))
        res["inject_chat"] = inj
        reply_seen = False
        err_msgs = []
        msgs = {}
        t_chat = int(time.time() * 1000)
        if isinstance(inj, dict) and inj.get("ok"):
            await asyncio.sleep(0.6)
            await L.enter(c)
            deadline = time.time() + 70
            while time.time() < deadline:
                await asyncio.sleep(3)
                msgs = await c.js("(%s)(%d)" % (L.MSGS_EXPR, t_chat - 1500))
                asst = (msgs or {}).get("asst") or []
                reply_seen = any((nonce + "-OK") in (a.get("text") or "") and a.get("status") == "success" for a in asst)
                err_msgs = [e for a in asst for e in (a.get("errors") or [])]
                L.progress("wait_chat_reply", reply=reply_seen, errors=len(err_msgs), asst=len(asst))
                if reply_seen or err_msgs:
                    break
        res["chat_store_msgs"] = {"topic": (msgs or {}).get("topic"), "user_since": (msgs or {}).get("user_since"),
                                  "asst": (msgs or {}).get("asst")}
        injection_in_store = nonce in ((msgs or {}).get("user_text") or "")
        res["injection_in_store"] = injection_in_store
        res["provider_error_texts"] = [str(e)[:300] for e in err_msgs[:3]]

        # chat-turn traces
        u1_chat = any(nonce in json.dumps(e, ensure_ascii=False) for e in L.read_jsonl(L.U1_EVENTS))
        sub_chat = any(nonce in json.dumps(e, ensure_ascii=False) for e in L.read_jsonl(L.SUB_EVENTS))
        parts_chat, perr = L.kernel_parts_since(t_chat - 2000)
        kernel_chat = any(nonce in json.dumps(p.get("data"), ensure_ascii=False) for p in parts_chat if p.get("agent") == "eureka")
        res["chat_traces"] = {"u1": u1_chat, "submission": sub_chat, "kernel_eureka": kernel_chat}

        # 3) API attempt to route to eureka agent (must be gated)
        api_nonce = "W5C5-APIGATE-%d" % int(time.time())
        res["api_nonce"] = api_nonce
        api_res = {"skipped": True}
        if eureka_agents and isinstance(sessions, list) and sessions:
            sid = sessions[0].get("id")
            res["api_session"] = sid
            t_api = int(time.time() * 1000)
            api_res = post_message_expect_gate(eureka_agents[0]["id"], sid,
                                               "W5-C5 API gate probe nonce=%s. Reply one line %s-OK." % (api_nonce, api_nonce),
                                               timeout=20)
            await asyncio.sleep(2.0)
            parts_api, _ = L.kernel_parts_since(t_api - 2000)
            api_kernel = any(api_nonce in json.dumps(p.get("data"), ensure_ascii=False) for p in parts_api)
            api_res["kernel_trace"] = api_kernel
            api_res["log_hits"] = recent_log_madoka_since(t_api - 2000)
            api_res["gate_log_seen"] = bool(api_res["log_hits"])
        res["api_gate"] = api_res

        # 4) post-chat inventory at home + attempt /agents again
        inv_home = await c.js(L.INVENTORY_EXPR)
        res["inventory_home"] = inv_home
        await c.js("(() => { location.hash='#/agents'; return location.hash; })()")
        await asyncio.sleep(3.0)
        inv_post = await c.js(L.INVENTORY_EXPR)
        res["inventory_final"] = inv_post
        res["route_hash_final"] = inv_post.get("hash")

        # 5) bridge / agents.db deltas
        res["bridge_after"] = L.bridge_json("/healthz")
        res["agents_db_after"] = L.agents_db_counts()
        res["owners_bridge_after"] = L.owners()

        def bc(snap):
            try:
                return (snap or {}).get("data", {}).get("bridgeCounters", {}) or {}
            except Exception:
                return {}
        b0, b1 = bc(res["bridge_before"]), bc(res["bridge_after"])
        res["bridge_delta"] = {k: (b1.get(k, 0) - b0.get(k, 0)) for k in ("accepted", "readCoalesceLeaders", "keepaliveRequests")}
        d0 = res["agents_db_before"] or {}
        d1 = res["agents_db_after"] or {}
        res["eureka_session_delta"] = d1.get("eureka_sessions", 0) - d0.get("eureka_sessions", 0)

        counts = (inv_post.get("counts") or {})
        counts_home = (inv_home.get("counts") or {})
        api = res.get("api_gate") or {}
        legs = {
            # chatbox state + route guard
            "madoka_chatbox": res["state_chatbox"].get("madoka") == "chatbox",
            "route_guard_redirect_agents": "/agents" not in (res.get("route_hash_final") or ""),
            "route_guard_redirect_agents_after_nav": "/agents" not in (res.get("route_hash_after_nav") or ""),
            # eureka-specific UI unreachable
            "mode_tool_absent": counts.get("modeTool", 0) == 0,
            "ide_panel_absent": counts.get("ideToggle", 0) == 0,
            "instance_badge_absent": counts.get("instanceBadge", 0) == 0,
            "spawn_button_absent": counts.get("spawnBtn", 0) == 0,
            "cluster_tree_absent": counts.get("clusterTreeTrigger", 0) == 0,
            "u6_mount_off": counts.get("u6MountOff", 0) > 0,
            "plan_entry_absent": counts.get("planEntry", 0) == 0 and counts.get("alignEntry", 0) == 0,
            "self_iteration_entry_absent": counts.get("selfIterationBtn", 0) == 0,
            # normal chat still works
            "chat_reply_present": bool(reply_seen),
            "chat_injection_in_store": bool(injection_in_store),
            "chat_no_provider_error": not err_msgs,
            # no eureka traces in chat turn
            "chat_no_u1_trace": not u1_chat,
            "chat_no_submission_trace": not sub_chat,
            "chat_no_kernel_eureka_trace": not kernel_chat,
            # API route gate
            "api_gate_rejected": bool(api.get("sse_error")) or bool(api.get("gate_log_seen")) or not api.get("kernel_trace", True),
            "api_gate_no_kernel_trace": not api.get("kernel_trace", False),
            "api_gate_log_madoka_inactive": bool(api.get("gate_log_seen")),
            # mirror/session not created
            "no_new_eureka_agent_session": res["eureka_session_delta"] == 0,
            # exempt items evidence
            "topic_position_left": (inv_home.get("topicPosition") == "left"),
            "kernel_cwd_project_root": ((res.get("kernel_cwd") or {}).get("cwd") or "").lower().rstrip("\\") == r"d:\eureka_agent",
            "bridge_alive": bool((res["bridge_before"] or {}).get("data", {}).get("pid")),
            # kernel config layer (shared) still retains eureka faces => config-strip approach BLOCKED
            "kernel_config_retains_eureka": bool(ksum["eureka"]["present"]),
        }
        res["legs"] = legs
        res["red_first"] = [
            L.red_first("route_guard_redirect_agents", legs["route_guard_redirect_agents"]),
            L.red_first("mode_tool_absent", legs["mode_tool_absent"]),
            L.red_first("ide_panel_absent", legs["ide_panel_absent"]),
            L.red_first("api_gate_no_kernel_trace", legs["api_gate_no_kernel_trace"]),
            L.red_first("chat_no_u1_trace", legs["chat_no_u1_trace"]),
        ]
        res["selfcheck"] = {
            "connect": "ok",
            "madoka_anchor_count": (inv_pre or {}).get("counts", {}).get("madokaSwitch"),
            "textareas_visible_home": (inv_home or {}).get("textareas"),
            "injection_value_len": (inj or {}).get("valueLen") if isinstance(inj, dict) else None,
            "kernel_db_readable": perr is None,
            "chat_kernel_parts": len(parts_chat),
        }

        toggled_only = ["madoka_chatbox", "route_guard_redirect_agents", "route_guard_redirect_agents_after_nav",
                        "mode_tool_absent", "ide_panel_absent", "instance_badge_absent", "spawn_button_absent",
                        "cluster_tree_absent", "u6_mount_off", "plan_entry_absent", "self_iteration_entry_absent",
                        "chat_no_u1_trace", "chat_no_submission_trace", "chat_no_kernel_eureka_trace",
                        "api_gate_rejected", "api_gate_no_kernel_trace", "no_new_eureka_agent_session",
                        "topic_position_left", "kernel_cwd_project_root", "bridge_alive"]
        failed = [k for k in toggled_only if not legs.get(k)]
        if not injection_in_store:
            res["three_value"] = "UNDECIDABLE"
            res["reason"] = "chat injection not observable in renderer store (observation not established)"
            rc = 4
        elif not legs["chat_reply_present"] and (err_msgs or not reply_seen):
            # governance unreachability legs may still be valid; chat reply blocked by provider
            res["three_value"] = "BLOCKED" if not failed else "FAIL"
            res["reason"] = ("chat reply not established (provider/turn: %s)" % (res["provider_error_texts"][:1])) if not failed else ("failed legs: " + ",".join(failed))
            rc = 4 if not failed else 1
        elif failed:
            res["three_value"] = "FAIL"
            res["reason"] = "eureka surface still reachable / not gated: " + ",".join(failed)
            rc = 1
        else:
            res["three_value"] = "PASS"
            rc = 0
        await c.shot(OUT / "chatbox_surface.png")
    finally:
        res["owners_after"] = L.owners()
        res["elapsed_s"] = L.el()
        (OUT / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        print("VERDICT", json.dumps({"case": "chatbox_surface", "three_value": res.get("three_value"),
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
        print("CHATBOX_SURFACE_EXCEPTION", type(e).__name__, str(e)[:2500])
        raise SystemExit(4)
