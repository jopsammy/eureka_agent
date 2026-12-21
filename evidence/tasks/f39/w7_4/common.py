# -*- coding: utf-8 -*-
"""W7-4 f39 T10 whole-line live helpers (dev-47 / offset 47).

Self-contained wrapper over live_common (read-only product access). Offset-47 env
is set BEFORE importing live_common so cdp_common binds CDP 9380 / vite 5220.
Writes only under test_reports/f39/w7_4/.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import time

ROOT = r"D:\eureka_agent"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = HERE

INSTANCE = "dev-47"
OFFSET = 47
CDP_PORT = 9380
VITE_PORT = 5220
API_PORT = 23380
KERNEL = "http://127.0.0.1:4096"
BRIDGE = "http://127.0.0.1:8770"
CHERRY_DB = os.path.join(ROOT, "test_reports", "instances", "dev-47", "userData", "Data", "agents.db")
RUNTIME_PORTS = os.path.join(ROOT, "test_reports", "runtime_ports_dev-47.json")

# env MUST be set before live_common import (cdp_common reads it at import time)
os.environ["R9_CDP_PORT"] = str(CDP_PORT)
os.environ["R9_VITE_PORT"] = str(VITE_PORT)
os.environ["R9_KERNEL_BASE"] = KERNEL
os.environ["R9_CHERRY_DB"] = CHERRY_DB

LIVE = os.path.join(ROOT, "test_reports", "f39", "w7", "live_20261105")
if LIVE not in sys.path:
    sys.path.insert(0, LIVE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import live_common as L  # noqa: E402

C = L.C


def write(name, payload):
    path = name if os.path.isabs(name) else os.path.join(OUT, name)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
    return path


def read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return None


def progress(obj):
    line = "PROGRESS " + json.dumps(obj, ensure_ascii=False)
    print(line, flush=True)
    pf = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if pf:
        try:
            with open(pf, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except Exception:
            pass


# ---------------------------------------------------------------- dev-47 specific joins
def kernel_to_cherry_map():
    """kernel ses_* -> {cherry, cherryParent} using dev-47 agents.db (explicit path)."""
    return L.kernel_to_cherry_map(db_path=CHERRY_DB)


def db_session_row(sid):
    return L.db_session_row(sid)


# ---------------------------------------------------------------- DOM snapshots
NODES_JS = r"""
(() => {
  const qa=(s)=>Array.from(document.querySelectorAll(s));
  const attr=(e,k)=>(e?e.getAttribute(k):null);
  const rec = document.querySelector('[data-terminal-record="true"]');
  return {
    href: location.href,
    timeOrigin: performance.timeOrigin,
    navMode: attr(document.querySelector('[data-nav-mode]'),'data-nav-mode'),
    navCurrent: attr(document.querySelector('[data-nav-current]'),'data-nav-current'),
    nodes: qa('[data-cluster-node]').map(el=>({
      id: attr(el,'data-cluster-node'), depth: attr(el,'data-cluster-depth'),
      state: attr(el,'data-state') || attr(el,'data-cluster-state'),
      activity: attr(el,'data-node-activity'), runId: attr(el,'data-run-id'),
      terminated: attr(el,'data-cluster-terminated'),
      bucket: attr(el,'data-cluster-bucket'), role: attr(el,'data-cluster-role')
    })),
    nodeCount: qa('[data-cluster-node]').length,
    receipts: qa('[data-terminal-record="true"]').length,
    receiptFrame: rec ? rec.getAttribute('data-frame-id') : null,
    receiptScope: rec ? rec.getAttribute('data-terminal-record-scope') : null,
    runningResidue: qa('[data-cluster-node][data-state="running"]').length,
    panelOpen: !!document.querySelector('[data-cluster-panel-root]'),
    duplicateIds: (() => {
      const ids = qa('[data-cluster-node]').map(e => e.getAttribute('data-cluster-node'));
      const seen = {}; const dup = [];
      for (const id of ids) { if (seen[id]) dup.push(id); seen[id] = 1; }
      return dup;
    })()
  };
})()
"""


def facts_js(root_cherry):
    return r"""
    (() => {
      const root = %s;
      const keys = [];
      for (let i=0;i<localStorage.length;i++){
        const k = localStorage.key(i) || '';
        if (k.indexOf('eureka:cluster-terminal-facts:') === 0) keys.push(k);
      }
      const out = { rootKey: 'eureka:cluster-terminal-facts:' + (root || 'none'), keys: keys, facts: {} };
      try {
        const raw = localStorage.getItem(out.rootKey);
        if (raw) out.facts = JSON.parse(raw) || {};
      } catch(e) { out.err = String(e); }
      return out;
    })()
    """ % json.dumps(root_cherry or "")


SURFACE_JS = r"""
(() => {
  const out = { store: null, methods: null, hasGet: false, hasList: false, hasByFrame: false };
  try {
    const st = window.api && window.api.agentSessionStream;
    out.store = !!(st && st.terminalRecordStore);
    if (out.store) {
      out.methods = Object.keys(st.terminalRecordStore).sort();
      out.hasGet = typeof st.terminalRecordStore.get === 'function';
      out.hasList = typeof st.terminalRecordStore.list === 'function';
      out.hasByFrame = typeof st.terminalRecordStore.getByFrameId === 'function';
    }
  } catch(e) { out.err = String(e); }
  return out;
})()
"""


def store_list_js(sid):
    return r"""
    (async () => {
      const api = window.api && window.api.agentSessionStream && window.api.agentSessionStream.terminalRecordStore;
      if (!api) return { present: false };
      const list = await api.list(%s);
      return { present: true, count: Array.isArray(list) ? list.length : 0, records: list || [] };
    })()
    """ % json.dumps(sid)


def store_get_js(sid, run_id, frame_id):
    return r"""
    (async () => {
      const api = window.api && window.api.agentSessionStream && window.api.agentSessionStream.terminalRecordStore;
      if (!api) return { present: false };
      const byRun = await api.get({ sessionId: %s, runId: %s });
      const byFrame = await api.getByFrameId(%s);
      return { present: true, byRun, byFrame };
    })()
    """ % (json.dumps(sid), json.dumps(run_id), json.dumps(frame_id))


async def snapshot(cdp):
    return await cdp.eval(NODES_JS) or {}


SEND_BUTTON_JS = r"""
(() => {
  const el = document.querySelector('.icon-ic_send')
    || Array.from(document.querySelectorAll('[role="button"]')).find(e => /send|发送/i.test(e.getAttribute('aria-label')||''));
  if (!el) return { ok: false, reason: 'no_send' };
  const disabled = el.getAttribute('aria-disabled') === 'true' || el.disabled === true;
  if (disabled) return { ok: false, reason: 'disabled' };
  el.click();
  return { ok: true };
})()
"""

FOCUS_ONLY_JS = r"""
(() => {
  const areas = Array.from(document.querySelectorAll('textarea'));
  const ta = areas.find(t => (t.getAttribute('placeholder') || '').includes('输入消息'))
    || areas.find(t => (t.getAttribute('placeholder') || '').includes('输入'))
    || areas.find(t => !t.disabled && !t.readOnly) || null;
  if (!ta) return { ok: false };
  ta.focus();
  return { ok: true, disabled: !!ta.disabled, readOnly: !!ta.readOnly };
})()
"""


async def inject_prompt_robust(cdp, text, attempts=3):
    """Insert text, explicitly focus the composer, press Enter; fallback = click the send icon.
    Returns ok=True only when the composer is empty after submit (message actually sent)."""
    last = {"attempts": []}
    for i in range(attempts):
        focus = await cdp.eval(L.FOCUS_CLEAR_JS) or {}
        if not focus.get("ok"):
            last["attempts"].append({"i": i, "focus": focus})
            await asyncio.sleep(0.5)
            continue
        await cdp.cmd("Input.insertText", {"text": text}, timeout=15.0)
        await asyncio.sleep(0.3)
        # explicit focus (a pending U6 question card can steal focus) then Enter
        await cdp.eval(FOCUS_ONLY_JS)
        for kind, extra in (
            ("rawKeyDown", {"text": "\r", "unmodifiedText": "\r"}),
            ("char", {"text": "\r", "unmodifiedText": "\r"}),
            ("keyUp", {}),
        ):
            params = {"type": kind, "key": "Enter", "code": "Enter",
                      "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13}
            params.update(extra)
            await cdp.cmd("Input.dispatchKeyEvent", params, timeout=15.0)
        await asyncio.sleep(0.7)
        after = await cdp.eval(L.C.COMPOSER_STATE_JS) or {}
        rec = {"i": i, "focus": focus, "after": after}
        last["attempts"].append(rec)
        if after.get("value_empty") is True:
            return {"ok": True, "via": "enter", "attempt": i + 1, "focus": focus, "after": after}
        # fallback: re-set text (Enter may have consumed nothing) and click the send icon
        await cdp.eval(L.FOCUS_CLEAR_JS)
        await cdp.cmd("Input.insertText", {"text": text}, timeout=15.0)
        await asyncio.sleep(0.25)
        send = await cdp.eval(SEND_BUTTON_JS) or {}
        rec["send"] = send
        if send.get("ok"):
            await asyncio.sleep(0.8)
            after2 = await cdp.eval(L.C.COMPOSER_STATE_JS) or {}
            rec["after_send"] = after2
            if after2.get("value_empty") is True:
                return {"ok": True, "via": "send_icon", "attempt": i + 1, "after": after2}
        await asyncio.sleep(0.4)
    return {"ok": False, **last}


async def wait_dom_nodes(cdp, target, leaf, budget_s=20.0):
    start = time.monotonic()
    last = {}
    while time.monotonic() - start < budget_s:
        last = await snapshot(cdp)
        by = {n.get("id"): n for n in last.get("nodes") or []}
        if target in by and leaf in by:
            last["ready"] = True
            return last
        await asyncio.sleep(0.3)
    last["ready"] = False
    return last


def dom_root_of(snap):
    for n in snap.get("nodes") or []:
        if str(n.get("depth")) == "0":
            return n.get("id")
    return None


async def facts_of(cdp, root_cherry):
    return await cdp.eval(facts_js(root_cherry)) or {}


def node_by(nodes, cid):
    for n in nodes or []:
        if n.get("id") == cid:
            return n
    return {}


async def wait_tree(cdp, nonce, require_target_busy=True, require_leaf_busy=True,
                    budget_s=100.0, root_kernel=None):
    """Wait until root -> B -> C tree exists (both registered) and busy as required.

    Root detection matches the unique nonce across recent root sessions (sorted by
    updated desc); it deliberately does NOT filter by a t0 cutoff, because a freshly
    created root's last update can predate the loop start. Emits a heartbeat each poll.
    """
    start = time.monotonic()
    last = {}
    rk = root_kernel
    while time.monotonic() - start < budget_s:
        if not rk:
            cands = []
            for s in L.kernel_sessions(400):
                sid = s.get("id")
                if not sid or s.get("parentID"):
                    continue
                cands.append(s)
            cands.sort(key=lambda s: int((s.get("time") or {}).get("updated") or 0), reverse=True)
            for s in cands[:60]:
                sid = s.get("id")
                try:
                    if nonce in json.dumps(L.kernel_messages(sid), ensure_ascii=False):
                        rk = sid
                        break
                except Exception:
                    continue
        if not rk:
            progress({"phase": "wait_tree", "root": None, "elapsed_s": round(time.monotonic() - start, 1)})
            await asyncio.sleep(1.5)
            continue
        tree = L.session_tree(rk, depth=5)
        st = L.kernel_map_status()
        edges = tree.get("edges") or {}
        b = (edges.get(rk) or [None])[0]
        c = (edges.get(b) or [None])[0] if b else None
        last = {"root_kernel": rk, "target_kernel": b, "leaf_kernel": c,
                "status": {s: st.get(s) for s in tree.get("sessions") or []}}
        if b and c:
            m2 = kernel_to_cherry_map()
            last["cherry"] = {"root": (m2.get(rk) or {}).get("cherry"),
                              "target": (m2.get(b) or {}).get("cherry"),
                              "leaf": (m2.get(c) or {}).get("cherry")}
            target_busy = st.get(b) == "busy"
            leaf_busy = st.get(c) == "busy"
            ok_target = target_busy or not require_target_busy
            ok_leaf = leaf_busy or not require_leaf_busy
            if ok_target and ok_leaf and last["cherry"]["root"] and last["cherry"]["target"] and last["cherry"]["leaf"]:
                last["ready"] = True
                last["waited_ms"] = round((time.monotonic() - start) * 1000, 1)
                progress({"phase": "wait_tree", "ready": True, "root": rk, "b": b, "c": c,
                          "cherry": last["cherry"], "status": last["status"]})
                return last
        progress({"phase": "wait_tree", "root": rk, "b": b, "c": c,
                  "status": last.get("status"), "cherry": last.get("cherry"),
                  "elapsed_s": round(time.monotonic() - start, 1)})
        await asyncio.sleep(1.5)
    last["waited_ms"] = round((time.monotonic() - start) * 1000, 1)
    last["ready"] = False
    return last


# ---------------------------------------------------------------- UI terminate
def open_node_js(node_id):
    return r"""
    (() => { const el=document.querySelector('[data-cluster-node="%s"]'); if(!el) return {ok:false,reason:'no_node'};
      el.click(); return {ok:true}; })()
    """ % node_id


def click_action_js(node_id):
    return r"""
    (() => { const b=document.querySelector('[data-cluster-action="terminate"][data-cluster-action-target="%s"]');
      if(!b) return {ok:false, reason:'no_action'};
      const d=!!b.disabled; b.click(); return {ok:true, disabled:d, text:(b.innerText||'').slice(0,40)}; })()
    """ % node_id


CONFIRM_JS = r"""
(() => { const b=document.querySelector('[data-terminate-confirm="true"]') || document.querySelector('[data-terminate-entry="true"]');
  if(!b) return {ok:false}; const d=!!b.disabled; b.click(); return {ok:true, disabled:d}; })()
"""


async def terminate_node_via_ui(cdp, node_id, res_out, budget_modal_s=8.0):
    await cdp.eval(open_node_js(node_id))
    await asyncio.sleep(0.8)
    act = await cdp.eval(click_action_js(node_id)) or {}
    res_out["action"] = act
    modal_ok = False
    end = time.monotonic() + budget_modal_s
    while time.monotonic() < end:
        if await cdp.eval("(() => !!document.querySelector('[data-terminate-modal]'))()"):
            modal_ok = True
            break
        await asyncio.sleep(0.2)
    res_out["terminate_modal_open"] = modal_ok
    if not modal_ok:
        return {"ok": False, "reason": "modal_not_open"}
    conf = await cdp.eval(CONFIRM_JS) or {}
    res_out["confirm"] = conf
    return {"ok": bool(conf.get("ok")), "confirm": conf}


def settle_status(kernel_ids, budget_s=25.0):
    """Blocking poll (bounded) until none of the kernel ids is busy. Returns trace."""
    trace = []
    t0 = time.monotonic()
    while time.monotonic() - t0 < budget_s:
        st = L.kernel_map_status()
        row = {"t": round((time.monotonic() - t0) * 1000),
               **{sid: st.get(sid) for sid in kernel_ids}}
        trace.append(row)
        progress({"phase": "settle", **row})
        if all(st.get(sid) != "busy" for sid in kernel_ids):
            break
        time.sleep(0.5)
    return trace
