# -*- coding: utf-8 -*-
"""W5-C5 shared helpers: CDP client, DOM/store probes, kernel/bridge/DB evidence.

Read-only against shared kernel 4096 / bridge 8770 / human Cherry 23333.
No prompt injection here; probes import this module.
"""
import base64
import json
import os
import pathlib
import sqlite3
import sys
import time
import urllib.request

import psutil
import websockets

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

CDP = 9378
VITE = "5218"
API = 23378
TAG = "dev-45"
OFFSET = 45
INST_PORTS = (5218, 9378, 23378)
SHARED_PORTS = (4096, 8770, 23333)
ALL_PORTS = INST_PORTS + SHARED_PORTS

BRIDGE = "http://127.0.0.1:8770"
KERNEL = "http://127.0.0.1:4096"
KDB = pathlib.Path.home() / ".local" / "share" / "opencode" / "opencode-dev.db"
DEVROOT = pathlib.Path(r"D:\eureka_agent\test_reports\instances\dev-45")
AGENTS_DB = DEVROOT / "userData" / "Data" / "agents.db"
API_CACHE = DEVROOT / "userData" / "api-server-config-cache.json"
U1_EVENTS = pathlib.Path(r"D:\eureka_agent\modules\模块1_治理事件日志\data\events.jsonl")
SUB_EVENTS = pathlib.Path(r"D:\eureka_agent\modules\模块3_控制面闸门\data\submission_events.jsonl")
OUTROOT = pathlib.Path(r"D:\eureka_agent\test_reports\f26\w5_c5")

T0 = time.monotonic()


def el():
    return round(time.monotonic() - T0, 1)


def progress(name, **kw):
    print("PROGRESS", json.dumps({"phase": name, "at": el(), **kw}, ensure_ascii=False), flush=True)


def avail_mb():
    return int(psutil.virtual_memory().available / (1024 * 1024))


def listen_owner(port):
    out = set()
    try:
        for c in psutil.net_connections(kind="inet"):
            if c.laddr and c.laddr.port == port and c.status == psutil.CONN_LISTEN and c.pid:
                out.add(c.pid)
    except Exception:
        pass
    return sorted(out)


def owners(ports=ALL_PORTS):
    out = {}
    for c in psutil.net_connections(kind="inet"):
        if c.laddr and c.laddr.port in ports and c.status == psutil.CONN_LISTEN:
            out.setdefault(str(c.laddr.port), []).append(c.pid)
    return out


def api_key():
    try:
        return json.loads(API_CACHE.read_text(encoding="utf-8")).get("apiKey") or ""
    except Exception:
        return ""


def http_json(path, method="GET", body=None, timeout=10):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(KERNEL + path, data=data, method=method)
    if body is not None:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def bridge_json(path, timeout=8):
    try:
        with urllib.request.urlopen(BRIDGE + path, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except Exception as e:  # noqa: BLE001
        return {"err": str(e)[:200]}


def api_json(path, timeout=10):
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (API, path))
    k = api_key()
    if k:
        req.add_header("x-api-key", k)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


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


def kernel_cfg():
    return http_json("/config", timeout=15)


def kernel_cfg_summary(cfg):
    agents = cfg.get("agent") or {}
    def prom(name):
        v = agents.get(name) or {}
        p = v.get("prompt") or ""
        return {"present": name in agents, "prompt_len": len(p),
                "mode": v.get("mode"), "perm_kinds": list((v.get("permission") or {}).keys())}
    e = agents.get("eureka") or {}
    perm = e.get("permission") or {}
    deny_counts = {}
    for kind, rules in perm.items():
        if isinstance(rules, dict):
            deny_counts[kind] = sum(1 for v in rules.values() if v == "deny")
    return {
        "agent_keys": list(agents.keys()),
        "eureka": prom("eureka"),
        "GN-004": prom("GN-004"),
        "Geass": prom("Geass"),
        "Homura": prom("Homura"),
        "eureka_permission_deny_counts": deny_counts,
        "model": cfg.get("model"),
        "skill_paths": (cfg.get("skills") or {}).get("paths"),
        "instructions": cfg.get("instructions"),
    }


def kernel_cwd():
    for c in psutil.net_connections(kind="inet"):
        if c.laddr and c.laddr.port == 4096 and c.status == psutil.CONN_LISTEN and c.pid:
            try:
                return {"pid": c.pid, "name": psutil.Process(c.pid).name(), "cwd": psutil.Process(c.pid).cwd()}
            except Exception as e:  # noqa: BLE001
                return {"pid": c.pid, "err": str(e)[:120]}
    return None


def kernel_sessions_since(ts_ms):
    try:
        c = sqlite3.connect(str(KDB))
    except Exception as e:  # noqa: BLE001
        return [], "db_error:" + str(e)[:120]
    try:
        rows = list(c.execute(
            "SELECT id,agent,title,time_created FROM session WHERE time_created>=? ORDER BY time_created",
            (ts_ms,)))
    finally:
        c.close()
    return [{"id": r[0], "agent": r[1], "title": r[2], "time_created": r[3]} for r in rows], None


def kernel_parts_since(ts_ms):
    try:
        c = sqlite3.connect(str(KDB))
    except Exception as e:  # noqa: BLE001
        return [], "db_error:" + str(e)[:120]
    try:
        rows = list(c.execute(
            "SELECT p.id,p.session_id,p.data,m.data,s.agent FROM part p "
            "JOIN session s ON s.id=p.session_id LEFT JOIN message m ON m.id=p.message_id "
            "WHERE p.time_created>=? ORDER BY p.time_created", (ts_ms,)))
    finally:
        c.close()
    out = []
    for pid, sid, data, mdata, agent in rows:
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


def agents_db_counts():
    try:
        c = sqlite3.connect(str(AGENTS_DB))
    except Exception as e:  # noqa: BLE001
        return {"err": str(e)[:120]}
    try:
        eureka_agent = "agent_1793974932418_72luwl29r"
        n_eureka = list(c.execute("SELECT count(*) FROM sessions WHERE agent_id=?", (eureka_agent,)))[0][0]
        max_ct = list(c.execute("SELECT coalesce(max(created_at),0) FROM sessions"))[0][0]
        mirrored = list(c.execute(
            "SELECT count(*) FROM sessions WHERE agent_id=? AND agent_session_id IS NOT NULL AND agent_session_id<>''",
            (eureka_agent,)))[0][0]
        recent = list(c.execute(
            "SELECT id,agent_id,agent_session_id,created_at FROM sessions ORDER BY created_at DESC LIMIT 3"))
        return {"eureka_sessions": n_eureka, "eureka_mirrored": mirrored,
                "max_created_at": max_ct,
                "recent": [{"id": r[0], "agent_id": r[1], "kernel": r[2], "created_at": r[3]} for r in recent]}
    finally:
        c.close()


def agents_list():
    try:
        d = api_json("/v1/agents")
        arr = d.get("data") if isinstance(d, dict) else d
        out = []
        for a in arr or []:
            out.append({"id": a.get("id"), "name": a.get("name"), "type": a.get("type"), "model": a.get("model")})
        return out
    except Exception as e:  # noqa: BLE001
        return {"err": str(e)[:160]}


def list_sessions(agent_id):
    try:
        d = api_json("/v1/agents/%s/sessions" % agent_id)
        arr = d.get("data") if isinstance(d, dict) else d
        out = []
        for s in arr or []:
            out.append({"id": s.get("id"), "kernel": s.get("agent_session_id") or s.get("agentSessionId"),
                        "name": s.get("name"), "agent_type": s.get("agent_type")})
        return out
    except Exception as e:  # noqa: BLE001
        return {"err": str(e)[:160]}


class C:
    def __init__(self, ws):
        self.ws = ws
        self.i = 0
        self.p = {}
        self.ev = []
        self.r = None

    async def start(self):
        import asyncio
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
        import asyncio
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
            await self.send("Input.dispatchMouseEvent", {"type": typ, "x": rect["x"], "y": rect["y"],
                                                        "button": "left", "clickCount": 1})
        return rect

    async def shot(self, path):
        try:
            r = await self.send("Page.captureScreenshot", {"format": "png"}, timeout=20)
            if r.get("data"):
                path.write_bytes(base64.b64decode(r["data"]))
        except Exception:
            pass

    async def close(self):
        import asyncio
        if self.r:
            self.r.cancel()
            await asyncio.gather(self.r, return_exceptions=True)


async def connect():
    pages = json.load(urllib.request.urlopen("http://127.0.0.1:%d/json" % CDP, timeout=8))
    page = [x for x in pages if x.get("type") == "page" and VITE in x.get("url", "")]
    if not page:
        page = [x for x in pages if x.get("type") == "page"]
    ws = await websockets.connect(page[0]["webSocketDebuggerUrl"], max_size=1 << 26)
    c = C(ws)
    await c.start()
    await c.send("Runtime.enable")
    await c.send("Network.enable")
    return c, ws


STATE_EXPR = r"""(() => {
  const sw = document.querySelector('[data-madoka-switch]');
  const mt = document.querySelector('[data-eureka-mode-tool]');
  const st = (window.store && window.store.getState) ? window.store.getState() : {};
  const settings = st.settings || {};
  return {
    url: location.href, hash: location.hash,
    madoka: sw ? sw.getAttribute('data-madoka-state') : null,
    phase: sw ? sw.getAttribute('data-madoka-phase') : null,
    tier: mt ? mt.getAttribute('data-eureka-tier') : null,
    hasModeTool: !!mt, modeToolCount: document.querySelectorAll('[data-eureka-mode-tool]').length,
    madokaAnchorCount: document.querySelectorAll('[data-madoka-switch]').length,
    textareas: [...document.querySelectorAll('textarea')].filter(t=>t.offsetParent!==null).length,
    text: document.body.innerText || '',
    madokaEnabled: settings.madokaEnabled,
    topicPosition: settings.topicPosition,
    toast: (document.querySelector('.ant-message-notice-error, .ant-notification-notice-error, .ant-message-error')||{}).innerText||null
  };
})()"""

INVENTORY_EXPR = r"""(() => {
  const q = (s) => document.querySelectorAll(s).length;
  const vis = (s) => [...document.querySelectorAll(s)].filter(e=>e.offsetParent!==null).length;
  const st = (window.store && window.store.getState) ? window.store.getState() : {};
  const settings = st.settings || {};
  const sw = document.querySelector('[data-madoka-switch]');
  const mt = document.querySelector('[data-eureka-mode-tool]');
  const u6 = document.querySelector('[data-u6-global-mount]');
  const jar = document.querySelector('[data-agent-row]');
  return {
    hash: location.hash, url: location.href,
    madoka: sw ? sw.getAttribute('data-madoka-state') : null,
    phase: sw ? sw.getAttribute('data-madoka-phase') : null,
    madokaEnabled: settings.madokaEnabled,
    topicPosition: settings.topicPosition,
    tier: mt ? mt.getAttribute('data-eureka-tier') : null,
    hasModeTool: !!mt,
    counts: {
      modeTool: q('[data-eureka-mode-tool]'),
      madokaSwitch: q('[data-madoka-switch]'),
      u6MountOn: q('[data-u6-global-mount="on"]'),
      u6MountOff: q('[data-u6-global-mount="off"]'),
      instanceBadge: q('[data-eureka="instance-badge"]'),
      spawnBtn: q('[data-eureka="spawn-instance-button"]'),
      selfIterationBtn: q('[data-eureka="self-iteration-hidden-button"]'),
      clusterTreeTrigger: q('[data-cluster-tree-trigger]'),
      clusterTreePanel: q('[data-cluster-tree-panel-placeholder]'),
      ideToggle: vis('[data-testid="ide-panel-toggle"]'),
      ideStage: q('[data-testid="ide-panel-width-stage"]'),
      planEntry: vis('[data-f25-plan-entry]'),
      alignEntry: vis('[data-f25-align-entry]'),
      agentSidePanel: q('[data-agent-side-panel]'),
      agentRow: q('[data-agent-row]'),
      delegationTotal: q('[data-delegation-total]'),
      blackboxPanel: q('[data-blackbox="panel"]'),
      blackboxAny: q('[data-blackbox]')
    },
    agentRowText: jar ? (jar.textContent||'').trim().slice(0,80) : null,
    textareas: vis('textarea'),
    bodyLen: (document.body.innerText||'').length,
    bodyHead: (document.body.innerText||'').slice(0,600),
    toast: (document.querySelector('.ant-message-notice-error, .ant-notification-notice-error, .ant-message-error')||{}).innerText||null
  };
})()"""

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
      try { const out = []; collect(x.content, out); blocksOf(x).forEach(b => collect(b.content, out)); return out.join('\n'); }
      catch (e) { return ''; }
    };
    const errsOf = (x) => blocksOf(x).map(b => b.error).filter(Boolean)
      .map(e => (e && (e.message || (() => { try { return JSON.stringify(e); } catch (_) { return String(e); } })())) || '').filter(Boolean);
    const since = (x) => { const t = Date.parse(x.createdAt || ''); return !isNaN(t) && t >= sinceMs; };
    const users = msgs.filter(x => x.role === 'user' && since(x));
    const assts = msgs.filter(x => x.role === 'assistant' && since(x));
    return { ok: true, topic, user_since: users.length, asst_since: assts.length,
      user_text: users.map(textOf).join('\n').slice(0, 900),
      asst: assts.map(x => ({id:x.id, status:x.status,
        model: x.model ? {id:x.model.id, provider:x.model.provider} : null,
        text: textOf(x).slice(0, 1200), errors: errsOf(x).slice(0, 3)})) };
  } catch (e) { return {ok:false, err:String(e)}; }
})"""

INJECT_EXPR = r"""((text) => {
  const tas=[...document.querySelectorAll('textarea')].filter(t=>t.offsetParent!==null);
  const ta = tas.find(t=>/输入消息|Enter|message|Send|发送/i.test(t.getAttribute('placeholder')||'')) || tas[tas.length-1];
  if (!ta) return {ok:false, reason:'no textarea'};
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set;
  setter.call(ta, text);
  ta.dispatchEvent(new Event('input',{bubbles:true}));
  ta.focus();
  return {ok:true, valueLen: ta.value.length, placeholder: ta.getAttribute('placeholder')};
})"""


async def enter(c):
    await c.send("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Enter", "code": "Enter",
                                            "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
    await c.send("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter", "code": "Enter",
                                            "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})


async def toggle_madoka(c, target, res_key, res, max_attempts=4):
    import asyncio
    trail = []
    st = await c.js(STATE_EXPR)
    for _attempt in range(max_attempts):
        trail.append({"at": el(), "state": {k: st.get(k) for k in ("madoka", "phase", "tier", "hash")}})
        progress("toggle_attempt", target=target, madoka=st.get("madoka"), phase=st.get("phase"))
        if st.get("madoka") == target:
            break
        for _ in range(30):
            if st.get("phase") in (None, "idle"):
                break
            await asyncio.sleep(0.5)
            st = await c.js(STATE_EXPR)
            progress("toggle_wait_idle", phase=st.get("phase"))
        clicked = await c.js("(()=>{const e=document.querySelector('[data-madoka-switch]');"
                             " const sw=e&&e.querySelector('[role=switch]')||e; if(sw) sw.click(); return !!sw;})()")
        trail.append({"at": el(), "clicked": clicked})
        for _ in range(20):
            await asyncio.sleep(0.8)
            st = await c.js(STATE_EXPR)
            progress("toggle_wait_target", phase=st.get("phase"), madoka=st.get("madoka"))
            if st.get("madoka") == target:
                break
        if st.get("madoka") == target:
            break
    res[res_key] = trail
    return st


async def ensure_eureka(c, res):
    import asyncio
    st = await c.js(STATE_EXPR)
    trail = [{"at": el(), "state": {k: st.get(k) for k in ("madoka", "phase", "tier", "hash")}}]
    if st.get("madoka") != "eureka":
        st = await toggle_madoka(c, "eureka", "toggle_eureka_trail", res)
        trail.append({"at": el(), "state": {k: st.get(k) for k in ("madoka", "phase", "tier", "hash")}})
    if "#/agents" not in (st.get("hash") or ""):
        await c.js("(() => { if(location.hash!=='#/agents') location.hash='#/agents'; return location.hash; })()")
        await asyncio.sleep(1.5)
        st = await c.js(STATE_EXPR)
        trail.append({"at": el(), "state": {k: st.get(k) for k in ("madoka", "tier", "hash")}})
    res["ensure_eureka_trail"] = trail
    return st


async def ensure_chatbox(c, res):
    st = await c.js(STATE_EXPR)
    if st.get("madoka") != "chatbox":
        st = await toggle_madoka(c, "chatbox", "toggle_chatbox_trail", res)
    else:
        res["toggle_chatbox_trail"] = [{"at": el(), "state": {k: st.get(k) for k in ("madoka", "phase", "tier", "hash")}}]
    return st


def red_first(name, cond):
    """Counterfactual: cond should be True in the pass run; invert it and expect AssertionError."""
    try:
        assert not cond, ""
        return {"leg": name, "red_first_ok": False, "note": "counterfactual did NOT fail (judge may be tautological)"}
    except AssertionError:
        return {"leg": name, "red_first_ok": True}


def select_eureka_agent_expr(agent_name):
    """Open the agent dropdown and click the menu item whose text equals agent_name."""
    return r"""((name) => {
      const row = document.querySelector('[data-agent-row]');
      if (!row) return {ok:false, reason:'no agent row'};
      const btn = row.querySelector('button');
      if (btn) btn.click();
      return {ok:true, opened:true};
    })(%s)""" % json.dumps(agent_name)


def click_menu_item_expr(label):
    return r"""((label) => {
      const items = [...document.querySelectorAll('.ant-dropdown-menu-item, [role="menuitem"]')].filter(e=>e.offsetParent!==null);
      const el = items.find(e => (e.textContent||'').trim() === label) || items.find(e => (e.textContent||'').trim().includes(label));
      if (!el) return {ok:false, candidates: items.map(e=>(e.textContent||'').trim()).slice(0,12)};
      el.click();
      return {ok:true, text:(el.textContent||'').trim()};
    })(%s)""" % json.dumps(label)


def count_text(expr):
    return expr
