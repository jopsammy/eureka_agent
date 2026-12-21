# -*- coding: utf-8 -*-
"""W5-L1b f26 chat x {sage,command,madness} MDLT probe on dev-45 (CDP 9378).

Flow: eureka mode ON -> real UI set tier -> real UI switch madoka OFF (chatbox)
      -> real prompt injection (native textarea setter + Enter) -> assistant reply.
Machine-judged legs:
  - madoka_chatbox, mode_tool_absent
  - assistant_reply_present (nonce-OK in rendered DOM)
  - no_provider_error (no API-key/auth error / error toast)
  - no_u1_trace / no_submission_trace / no_kernel_trace (nonce-scoped)
Includes red-first (counterfactual) + instrument self-check.
Never touches shared kernel 4096 / bridge 8770 / human Cherry 23333.
"""
import argparse
import asyncio
import base64
import json
import pathlib
import sqlite3
import time
import urllib.request

import psutil
import websockets

OUTROOT = pathlib.Path(r"D:\eureka_agent\test_reports\f26\w5l1b")
BRIDGE = "http://127.0.0.1:8770"
KDB = pathlib.Path.home() / ".local" / "share" / "opencode" / "opencode-dev.db"
SUB_EVENTS = pathlib.Path(r"D:\eureka_agent\modules\模块3_控制面闸门\data\submission_events.jsonl")
U1_EVENTS = pathlib.Path(r"D:\eureka_agent\modules\模块1_治理事件日志\data\events.jsonl")
CDP = "http://127.0.0.1:9378"
VITE = "5218"

TIER_UI = {"sage": "sage", "command": "command", "madness": "madness"}
TIER_BRIDGE = {"sage": "常规档", "command": "指挥档", "madness": "狂奔档"}

T0 = time.monotonic()


def el():
    return round(time.monotonic() - T0, 1)


def progress(phase, **kw):
    print("PROGRESS", json.dumps({"phase": phase, "at": el(), **kw}, ensure_ascii=False), flush=True)


def bridge_json(path):
    try:
        with urllib.request.urlopen(BRIDGE + path, timeout=8) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except Exception as e:  # noqa: BLE001
        return {"err": str(e)}


def read_jsonl(path):
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except Exception:
            pass
    return out


def kernel_parts_since(ts_ms):
    try:
        c = sqlite3.connect(str(KDB))
    except Exception as e:  # noqa: BLE001
        return [], "db_error:" + str(e)[:120]
    try:
        rows = list(c.execute(
            "SELECT p.id,p.session_id,p.data,s.agent,m.data FROM part p "
            "JOIN session s ON s.id=p.session_id LEFT JOIN message m ON m.id=p.message_id "
            "WHERE p.time_created>=? ORDER BY p.time_created", (ts_ms,)))
    finally:
        c.close()
    out = []
    for pid, sid, data, agent, mdata in rows:
        try:
            d = json.loads(data)
        except Exception:
            d = {"raw": str(data)[:200]}
        role = None
        try:
            role = json.loads(mdata).get("role") if mdata else None
        except Exception:
            role = None
        out.append({"part_id": pid, "session_id": sid, "agent": agent, "role": role,
                    "type": d.get("type"), "tool": d.get("tool"), "data": d})
    return out, None


def owners():
    out = {}
    for c in psutil.net_connections(kind="inet"):
        if c.laddr and c.laddr.port in (5218, 9378, 23378, 4096, 8770, 23333) and c.status == "LISTEN":
            out.setdefault(str(c.laddr.port), []).append(c.pid)
    return out


class C:
    def __init__(self, ws):
        self.ws = ws
        self.i = 0
        self.p = {}
        self.ev = []
        self.r = asyncio.ensure_future(self._read())

    async def _read(self):
        async for raw in self.ws:
            m = json.loads(raw)
            if "id" in m:
                f = self.p.pop(m["id"], None)
                if f and not f.done():
                    f.set_result(m)
            else:
                self.ev.append(m)

    async def send(self, method, params=None, timeout=25):
        self.i += 1
        f = asyncio.get_event_loop().create_future()
        self.p[self.i] = f
        await self.ws.send(json.dumps({"id": self.i, "method": method, "params": params or {}}))
        m = await asyncio.wait_for(f, timeout=timeout)
        if "error" in m:
            raise RuntimeError(m["error"])
        return m.get("result", {})

    async def js(self, expr, timeout=30):
        r = await self.send("Runtime.evaluate", {"expression": expr, "awaitPromise": True, "returnByValue": True}, timeout)
        if r.get("exceptionDetails"):
            raise RuntimeError(json.dumps(r["exceptionDetails"], ensure_ascii=False)[:2000])
        return r.get("result", {}).get("value")

    async def click_expr(self, expr):
        rect = await self.js(f"(() => {{ const el={expr}; if(!el) return null; const r=el.getBoundingClientRect();"
                            " if(r.width<=0||r.height<=0) return null; return {x:r.x+r.width/2,y:r.y+r.height/2}; })()")
        if not rect:
            return None
        for typ in ("mouseMoved", "mousePressed", "mouseReleased"):
            await self.send("Input.dispatchMouseEvent", {"type": typ, "x": rect["x"], "y": rect["y"], "button": "left", "clickCount": 1})
        return rect

    async def shot(self, path):
        try:
            r = await self.send("Page.captureScreenshot", {"format": "png"}, timeout=20)
            if r.get("data"):
                path.write_bytes(base64.b64decode(r["data"]))
        except Exception:
            pass

    async def close(self):
        self.r.cancel()
        await asyncio.gather(self.r, return_exceptions=True)


STATE_EXPR = r"""(() => ({
  url: location.href, hash: location.hash,
  madoka: (document.querySelector('[data-madoka-switch]')||{getAttribute:()=>null}).getAttribute('data-madoka-state'),
  phase: (document.querySelector('[data-madoka-switch]')||{getAttribute:()=>null}).getAttribute('data-madoka-phase'),
  tier: (document.querySelector('[data-eureka-mode-tool]')||{getAttribute:()=>null}).getAttribute('data-eureka-tier'),
  hasModeTool: !!document.querySelector('[data-eureka-mode-tool]'),
  modeToolCount: document.querySelectorAll('[data-eureka-mode-tool]').length,
  madokaAnchorCount: document.querySelectorAll('[data-madoka-switch]').length,
  textareas: [...document.querySelectorAll('textarea')].filter(t=>t.offsetParent!==null).length,
  text: document.body.innerText || '',
  toast: (document.querySelector('.ant-message-notice-error, .ant-notification-notice-error, .ant-message-error')||{}).innerText||null
}))()"""

MSGS_EXPR = r"""((sinceMs) => {
  try {
    const s = window.store.getState();
    const m = s.messages || {};
    const topic = m.currentTopicId;
    const idMap = m.messageIdsByTopic || {};
    const ids = Array.isArray(idMap[topic]) ? idMap[topic] : [];
    const ents = m.entities || {};
    const mb = (s.messageBlocks || {}).entities || {};
    const collect = (v, out) => {
      if (v == null) return;
      if (typeof v === 'string') { out.push(v); return; }
      if (Array.isArray(v)) { v.forEach(x => collect(x, out)); return; }
      if (typeof v === 'object') { for (const k of Object.keys(v)) { if (k === 'error') continue; collect(v[k], out); } }
    };
    const msgs = ids.map(id => ents[id]).filter(Boolean);
    const blocksOf = (x) => (Array.isArray(x.blocks) ? x.blocks : []).map(bid => mb[bid]).filter(Boolean);
    const textOf = (x) => {
      try {
        const out = [];
        collect(x.content, out);
        blocksOf(x).forEach(b => collect(b.content, out));
        return out.join('\n');
      } catch (e) { return ''; }
    };
    const errsOf = (x) => blocksOf(x).map(b => b.error).filter(Boolean)
      .map(e => (e && (e.message || (() => { try { return JSON.stringify(e); } catch (_) { return String(e); } })())) || '').filter(Boolean);
    const since = (x) => {
      const t = Date.parse(x.createdAt || '');
      return !isNaN(t) && t >= sinceMs;
    };
    const users = msgs.filter(x => x.role === 'user' && since(x));
    const assts = msgs.filter(x => x.role === 'assistant' && since(x));
    return {
      ok: true,
      topic,
      user_since: users.length,
      asst_since: assts.length,
      user_text: users.map(textOf).join('\n').slice(0, 900),
      asst: assts.map(x => ({id:x.id, status:x.status,
        model: x.model ? {id:x.model.id, provider:x.model.provider} : null,
        text: textOf(x).slice(0, 1200), errors: errsOf(x).slice(0, 3)}))
    };
  } catch (e) { return {ok:false, err:String(e), stack:String(e && e.stack || '').slice(0,500)}; }
})"""

INJECT_EXPR = r"""((text) => {
  const tas=[...document.querySelectorAll('textarea')].filter(t=>t.offsetParent!==null);
  const ta = tas.find(t=>/输入消息|Enter|message/i.test(t.getAttribute('placeholder')||'')) || tas[0];
  if (!ta) return {ok:false, reason:'no textarea'};
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set;
  setter.call(ta, text);
  ta.dispatchEvent(new Event('input',{bubbles:true}));
  ta.focus();
  return {ok:true, valueLen: ta.value.length};
})"""


async def enter(c):
    await c.send("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
    await c.send("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})


async def toggle_madoka(c, target, res_key, res):
    """Toggle via real UI with phase-idle guard + retry; records trail."""
    trail = []
    for _attempt in range(4):
        st = await c.js(STATE_EXPR)
        trail.append({"at": el(), "state": {k: st.get(k) for k in ("madoka", "phase", "tier", "hash")}})
        if st.get("madoka") == target:
            break
        for _ in range(24):
            if st.get("phase") in (None, "idle"):
                break
            await asyncio.sleep(0.5)
            st = await c.js(STATE_EXPR)
        await c.js("(()=>{const e=document.querySelector('[data-madoka-switch]'); const sw=e&&e.querySelector('[role=switch]')||e; if(sw) sw.click(); return !!sw;})()")
        for _ in range(16):
            await asyncio.sleep(0.8)
            st = await c.js(STATE_EXPR)
            if st.get("madoka") == target:
                break
        trail.append({"at": el(), "state": {k: st.get(k) for k in ("madoka", "phase", "tier", "hash")}})
        if st.get("madoka") == target:
            break
    res[res_key] = trail
    return st


async def ensure_eureka(c, res):
    st = await c.js(STATE_EXPR)
    trail = [{"at": el(), "state": {k: st.get(k) for k in ("madoka", "phase", "tier", "hash")}}]
    if st.get("madoka") != "eureka":
        st = await toggle_madoka(c, "eureka", "toggle_eureka_trail", res)
        trail.append({"at": el(), "state": {k: st.get(k) for k in ("madoka", "phase", "tier", "hash")}})
    for _ in range(6):
        if "#/agents" in (st.get("hash") or "") and st.get("hasModeTool"):
            break
        await c.js("(() => { if(location.hash!=='#/agents') location.hash='#/agents'; return location.hash; })()")
        await asyncio.sleep(1.6)
        st = await c.js(STATE_EXPR)
        trail.append({"at": el(), "state": {k: st.get(k) for k in ("madoka", "tier", "hash", "hasModeTool")}})
    res["ensure_eureka_trail"] = trail
    return st


async def switch_chat(c, res):
    st = await c.js(STATE_EXPR)
    progress("switch_chat", madoka=st.get("madoka"), madoka_phase=st.get("phase"), hash=st.get("hash"))
    if st.get("madoka") != "chatbox":
        st = await toggle_madoka(c, "chatbox", "switch_chat_trail", res)
    else:
        res["switch_chat_trail"] = [{"at": el(), "state": {k: st.get(k) for k in ("madoka", "phase", "tier", "hash")}}]
    return st


async def set_tier(c, target, res):
    trail = []
    for _ in range(7):
        ui = await c.js(STATE_EXPR)
        br = bridge_json("/api/governance/mode")
        cur = ui.get("tier") or ""
        trail.append({"at": el(), "ui_tier": cur, "bridge_mode": (br.get("data") or {}).get("mode")})
        progress("set_tier", target=target, ui_tier=cur)
        if cur == target:
            break
        await c.js("(()=>{const e=document.querySelector('[data-eureka-mode-tool]'); if(!e)return false; const sw=e.querySelector('[role=switch]')||e; sw.click(); return true;})()")
        await asyncio.sleep(1.6)
    res["set_tier_trail"] = trail
    ui = await c.js(STATE_EXPR)
    res["ui_tier_final"] = ui.get("tier")
    res["bridge_mode_final"] = bridge_json("/api/governance/mode")
    return ui


async def inject_and_send(c, prompt, nonce, res):
    inj = await c.js(f"({INJECT_EXPR})({json.dumps(prompt)})")
    res["inject"] = inj
    if not inj or not inj.get("ok"):
        return {"ok": False, "reason": "inject failed", "detail": inj}
    await asyncio.sleep(0.6)
    await enter(c)
    await asyncio.sleep(2)
    post = await c.js(STATE_EXPR)
    send_state = {"valueLen": await c.js("(() => { const ta=document.querySelector('textarea'); return ta?ta.value.length:null; })()"),
                  "bodyHasNonce": nonce in (post.get("text") or "")}
    if (send_state.get("valueLen") or 0) > 0:
        await c.click_expr("document.querySelector('i[aria-label=发送]')")
        await asyncio.sleep(2)
        post = await c.js(STATE_EXPR)
        send_state["bodyHasNonce"] = nonce in (post.get("text") or "")
        send_state["valueLen"] = await c.js("(() => { const ta=document.querySelector('textarea'); return ta?ta.value.length:null; })()")
    res["send_state"] = send_state
    return send_state


def red_first(cond_name, cond):
    try:
        assert not cond, ""
        return {"leg": cond_name, "red_first_ok": False, "note": "counterfactual did NOT fail (judge may be tautological)"}
    except AssertionError:
        return {"leg": cond_name, "red_first_ok": True}


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--combo", required=True)
    args = ap.parse_args()
    combo = args.combo
    tier = combo.split("_", 1)[1] if "_" in combo else combo
    OUT = OUTROOT / ("combo_" + combo)
    OUT.mkdir(parents=True, exist_ok=True)
    res = {"combo": combo, "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
           "owners_before": owners(), "steps": []}

    pages = json.load(urllib.request.urlopen(CDP + "/json", timeout=6))
    page = [x for x in pages if x.get("type") == "page" and VITE in x.get("url", "")][0]
    ws = await websockets.connect(page["webSocketDebuggerUrl"], max_size=1 << 26)
    c = C(ws)
    await c.send("Runtime.enable")
    await c.send("Network.enable")
    rc = 4
    try:
        # 1) eureka ON + set tier via real UI
        st = await ensure_eureka(c, res)
        if st.get("madoka") != "eureka":
            res["three_value"] = "BLOCKED"
            res["reason"] = "eureka off; cannot set tier before chat"
            raise SystemExit(4)
        await set_tier(c, TIER_UI[tier], res)
        if res.get("ui_tier_final") != TIER_UI[tier]:
            res["three_value"] = "BLOCKED"
            res["reason"] = "tier set failed (ui_tier=%s)" % res.get("ui_tier_final")
            raise SystemExit(4)

        # 2) switch to chatbox via real UI
        st = await switch_chat(c, res)
        if st.get("madoka") != "chatbox":
            res["three_value"] = "BLOCKED"
            res["reason"] = "madoka did not switch to chatbox"
            raise SystemExit(4)

        # instrument self-check anchors before injection
        res["selfcheck"] = {
            "madoka_anchor_count": st.get("madokaAnchorCount"),
            "textareas_visible": st.get("textareas"),
            "mode_tool_count": st.get("modeToolCount"),
            "hash": st.get("hash"),
        }

        # 3) real prompt injection
        nonce = f"W5L1B-{combo.upper()}-{int(time.time())}"
        res["nonce"] = nonce
        prompt = f"这是 W5-L1b f26 chat 组合探针（nonce={nonce}）。请只回复一行：{nonce}-OK。"
        res["prompt"] = prompt
        t_start_ms = int(time.time() * 1000)
        ss = await inject_and_send(c, prompt, nonce, res)
        if not ss.get("ok", True):
            res["three_value"] = "UNDECIDABLE"
            res["reason"] = "prompt injection failed"
            raise SystemExit(4)

        # 4) wait for a NEW assistant message (store-based; avoids prompt-echo false positive)
        deadline = time.time() + 65
        dom = {}
        msgs = {}
        reply_seen = False
        err_msgs = []
        while time.time() < deadline:
            await asyncio.sleep(3)
            dom = await c.js(STATE_EXPR)
            msgs = await c.js(f"({MSGS_EXPR})({t_start_ms - 1500})")
            asst = (msgs or {}).get("asst") or []
            reply_seen = any((nonce + "-OK") in (a.get("text") or "") and a.get("status") == "success" for a in asst)
            err_msgs = [e for a in asst for e in (a.get("errors") or [])]
            progress("wait_reply", reply=reply_seen, errors=len(err_msgs), asst=len(asst))
            if reply_seen or err_msgs:
                break

        res["final_dom"] = {k: (v if k != "text" else (v or "")[-1600:]) for k, v in (dom or {}).items()}
        res["store_msgs"] = {
            "topic": (msgs or {}).get("topic"),
            "user_since": (msgs or {}).get("user_since"),
            "asst_since": (msgs or {}).get("asst_since"),
            "asst": (msgs or {}).get("asst"),
        }
        injection_in_store = nonce in ((msgs or {}).get("user_text") or "")
        res["selfcheck"]["injection_in_store"] = injection_in_store
        provider_err = bool(err_msgs)
        res["provider_error_texts"] = [str(e)[:300] for e in err_msgs[:3]]
        if not reply_seen and not provider_err:
            res["three_value"] = "UNDECIDABLE"
            res["reason"] = "no new assistant reply and no provider/turn error within window (observation not established)"
            raise SystemExit(4)

        # 5) nonce-scoped governance/kernel traces
        u1_trace = any(nonce in json.dumps(e, ensure_ascii=False) for e in read_jsonl(U1_EVENTS))
        sub_trace = any(nonce in json.dumps(e, ensure_ascii=False) for e in read_jsonl(SUB_EVENTS))
        parts_all, db_err = kernel_parts_since(t_start_ms - 2000)
        kernel_trace = any(nonce in json.dumps(p.get("data"), ensure_ascii=False) for p in parts_all)
        res["traces"] = {"u1": u1_trace, "submission": sub_trace, "kernel": kernel_trace,
                         "kernel_db_error": db_err}
        res["provider_error"] = provider_err
        res["provider_error_text"] = (dom.get("toast") or "")[:200] if provider_err else None

        if not injection_in_store:
            res["three_value"] = "UNDECIDABLE"
            res["reason"] = "injected nonce not observable in renderer store user message (observation not established)"
            raise SystemExit(4)

        legs = {
            "madoka_chatbox": (dom.get("madoka") == "chatbox"),
            "mode_tool_absent": (dom.get("hasModeTool") is False),
            "assistant_reply_present": bool(reply_seen),
            "no_provider_error": (not provider_err),
            "no_u1_trace": (not u1_trace),
            "no_submission_trace": (not sub_trace),
            "no_kernel_trace": (not kernel_trace),
        }
        res["legs"] = legs
        res["red_first"] = [red_first("assistant_reply_present", legs["assistant_reply_present"]),
                            red_first("no_u1_trace", legs["no_u1_trace"])]
        gov_legs = ["madoka_chatbox", "mode_tool_absent", "no_u1_trace", "no_submission_trace", "no_kernel_trace"]
        gov_ok = all(legs[k] for k in gov_legs)
        if all(legs.values()):
            res["three_value"] = "PASS"
            rc = 0
        elif gov_ok and provider_err:
            res["three_value"] = "BLOCKED"
            res["reason"] = "chat governance legs PASS; reply=%s but provider/turn error observed after UI configuration" % reply_seen
            rc = 4
        else:
            res["three_value"] = "FAIL"
            res["reason"] = "governance/response leg failed: " + ",".join(k for k, v in legs.items() if not v)
            rc = 1

        # restore eureka + sage (leave the instance in eureka/sage for the next case)
        try:
            await ensure_eureka(c, {"ensure_eureka_trail": []})
            await set_tier(c, "sage", {"set_tier_trail": []})
        except Exception:
            pass
    finally:
        res["owners_after"] = owners()
        try:
            await c.shot(OUT / (combo + ".png"))
        except Exception:
            pass
        await c.close()
        await ws.close()
        res["elapsed_s"] = el()
        (OUT / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        print("VERDICT", json.dumps({"combo": combo, "three_value": res.get("three_value"),
                                     "legs": res.get("legs"), "reason": res.get("reason"),
                                     "elapsed": res.get("elapsed_s")}, ensure_ascii=False), flush=True)
    raise SystemExit(rc)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001
        print("COMBO_EXCEPTION", type(e).__name__, str(e)[:2500])
        raise SystemExit(4)
