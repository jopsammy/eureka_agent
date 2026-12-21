# -*- coding: utf-8 -*-
"""R17-UI-FALSIFY shared helpers (read-only on the dev-77 stack).

Discipline:
- Drives the REAL page (CDP 9410) with `Input.dispatchMouseEvent` (trusted pointer)
  as the primary path; DOM `.click()` only for the explicit contrast arm.
- No product / kernel / bridge / start_dev changes. Writes only under
  `test_reports/r17_ui_falsify/**` (run-scoped evidence dirs).
- Bounded loops only (deadline + tick cap). No shared restarts. offset-59 untouched.
"""
from __future__ import annotations

import asyncio
import ctypes
import json
import os
import sqlite3
import sys
import time

ROOT = r"D:\eureka_agent"
OUTROOT = os.path.join(ROOT, "test_reports", "r17_ui_falsify")
PROBES = os.path.join(ROOT, "test_reports", "f27", "r9", "probes")
if PROBES not in sys.path:
    sys.path.insert(0, PROBES)

RUNTIME_PORTS = os.path.join(ROOT, "test_reports", "runtime_ports_dev-77.json")
INSTANCE_TAG = "dev-77"
OFFSET = 77


def load_ports() -> dict:
    with open(RUNTIME_PORTS, "r", encoding="utf-8") as fh:
        d = json.load(fh)
    return d.get("ports") or {}


PORTS = load_ports()
CDP_PORT = int(PORTS.get("cdp") or 9410)
VITE_PORT = int(PORTS.get("vite") or 5250)
API_PORT = int(PORTS.get("api") or 23410)
KERNEL_PORT = int(os.environ.get("R17F_KERNEL_PORT") or PORTS.get("kernel") or 23349)
BRIDGE_PORT = int(os.environ.get("R17F_BRIDGE_PORT") or PORTS.get("bridge") or 8788)

KERNEL = "http://127.0.0.1:%d" % KERNEL_PORT
BRIDGE = "http://127.0.0.1:%d" % BRIDGE_PORT
CHERRY_DB = os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                         "userData-77", "Data", "agents.db")
KERNEL_DB = os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                         "kernel-data-77", "truth_eureka.db")

os.environ.setdefault("R9_CDP_PORT", str(CDP_PORT))
os.environ.setdefault("R9_VITE_PORT", str(VITE_PORT))
os.environ.setdefault("R9_KERNEL_BASE", KERNEL)
os.environ.setdefault("R9_CHERRY_DB", CHERRY_DB)

import cdp_common as C  # noqa: E402

CASE_WALL_S = float(os.environ.get("R17F_CASE_WALL", "110"))
STEP_WALL_S = 30.0


def now_ms() -> int:
    return int(time.time() * 1000)


def free_mb() -> int:
    class M(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

    st = M()
    st.dwLength = ctypes.sizeof(M)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
    return int(st.ullAvailPhys / (1024 * 1024))


def rss_mb() -> int:
    try:
        with open("/proc/self/status", "r", encoding="utf-8") as fh:  # not on win; unused
            return 0
    except OSError:
        pass
    try:
        import subprocess
        out = subprocess.run(
            ["tasklist", "/FI", "PID eq %d" % os.getpid(), "/FO", "CSV", "/NH"],
            capture_output=True, text=True, timeout=8, creationflags=0x08000000)
        parts = [p.strip('"') for p in (out.stdout or "").strip().split(",")]
        if len(parts) > 4:
            return int(parts[4].replace(",", "").replace(" K", "").strip()) // 1024
    except Exception:  # noqa: BLE001
        pass
    return 0


def http_json(method: str, url: str, timeout: float = 6.0):
    import urllib.request
    req = urllib.request.Request(url, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read().decode("utf-8", "replace")
            try:
                return {"code": r.status, "json": json.loads(body), "body": body[:600]}
            except Exception:
                return {"code": r.status, "json": None, "body": body[:600]}
    except Exception as exc:  # noqa: BLE001
        return {"code": "ERR", "json": None, "error": "%s:%s" % (type(exc).__name__, str(exc)[:200])}


# ---------------------------------------------------------------- JS faces
SNAP_JS = r"""
(() => {
  const qa = (s) => Array.from(document.querySelectorAll(s));
  const attr = (el, k) => (el ? el.getAttribute(k) : null);
  const R = (el) => { if (!el) return null; const r = el.getBoundingClientRect();
    return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height),
            cx: Math.round(r.x + r.width / 2), cy: Math.round(r.y + r.height / 2),
            vis: !!(r.width && r.height)}; };
  const txt = (el, n) => el ? String(el.innerText || el.textContent || '').slice(0, n || 240) : null;
  const areas = qa('textarea');
  const ta = areas.find(t => (t.getAttribute('placeholder') || '').includes('输入消息'))
    || areas.find(t => (t.getAttribute('placeholder') || '').includes('输入'))
    || areas[0] || null;
  const pauseSvg = document.querySelector('svg.lucide-circle-pause');
  const pauseBtn = pauseSvg ? (pauseSvg.closest('button') || pauseSvg.parentElement) : null;
  const trigger = document.querySelector('[data-cluster-tree-trigger]');
  const panel = document.querySelector('[data-cluster-panel-root]');
  const fs = document.querySelector('[data-cluster-fs-toggle]');
  const madoka = document.querySelector('[data-madoka-switch]');
  const mkRoot = madoka ? madoka.querySelector('[role=switch]') : null;
  const nodes = qa('[data-cluster-node]').map(el => ({
    id: attr(el, 'data-cluster-node'),
    sid: attr(el, 'data-r9-session-id'),
    role: attr(el, 'data-cluster-role'),
    depth: attr(el, 'data-cluster-depth'),
    state: attr(el, 'data-cluster-state') || attr(el, 'data-state'),
    solver: attr(el, 'data-cluster-solver'),
    activity: attr(el, 'data-node-activity'),
    terminated: attr(el, 'data-cluster-terminated'),
    canAct: attr(el, 'data-cluster-can-act'),
    runId: attr(el, 'data-run-id'),
    bucket: attr(el, 'data-cluster-bucket'),
    text: txt(el, 90),
    rect: R(el)
  }));
  const cards = qa('[data-cluster-card]').map(el => ({
    id: attr(el, 'data-cluster-card'),
    mode: attr(el, 'data-detail-mode'),
    outputKind: attr(el, 'data-output-kind'),
    text: txt(el, 500),
    rect: R(el)
  }));
  const card = document.querySelector('[data-cluster-card]');
  const errNote = document.querySelector('[data-child-detail-error="true"]');
  const loadNote = document.querySelector('[data-child-detail-status="loading"]');
  const taskBody = document.querySelector('[data-card-md="task"]');
  const outBody = document.querySelector('[data-card-md="report"]');
  const taskEmpty = document.querySelector('[data-card-section="task"] [data-card-empty="true"]');
  const outPlaceholder = document.querySelector('[data-card-md="report"] [data-output-placeholder="true"]');
  const terminationField = document.querySelector('[data-card-field="termination"]');
  const modal = document.querySelector('[data-terminate-modal="true"]');
  const confirm = document.querySelector('[data-terminate-entry="true"]');
  const actions = qa('[data-cluster-action]').map(el => ({
    kind: attr(el, 'data-cluster-action'),
    target: attr(el, 'data-cluster-action-target'),
    blocked: attr(el, 'data-cluster-action-blocked'),
    disabled: !!el.disabled,
    text: txt(el, 40),
    rect: R(el)
  }));
  const body = document.body ? String(document.body.innerText || '') : '';
  const selectedSidebar = qa('[data-testid^="session-item-"]').filter(e => {
    const c = String(e.className || '');
    const a = e.getAttribute('aria-current') || e.getAttribute('aria-selected') || '';
    return a === 'true' || a === 'page' || /(active|selected)/i.test(c);
  }).map(e => e.getAttribute('data-testid'));
  return {
    href: location.href,
    selectedSidebar: selectedSidebar,
    bodyLen: body.length,
    timeOrigin: performance.timeOrigin,
    now: performance.timeOrigin + performance.now(),
    dateNow: Date.now(),
    hasFocus: document.hasFocus(),
    visibility: document.visibilityState,
    madoka: { present: !!madoka, state: attr(madoka, 'data-madoka-state'),
              phase: attr(madoka, 'data-madoka-phase'),
              visual: mkRoot ? attr(mkRoot, 'data-madoka-visual') : null,
              rect: R(madoka) },
    textarea: { present: !!ta, disabled: ta ? !!ta.disabled : null,
                valueLen: ta ? ta.value.length : null, rect: R(ta) },
    pause: { present: !!pauseSvg, rect: R(pauseBtn),
             enabled: pauseBtn ? !pauseBtn.disabled : null,
             aria: pauseBtn ? pauseBtn.getAttribute('aria-label') : null },
    trigger: { present: !!trigger, rect: R(trigger) },
    panel: { open: !!panel, rect: R(panel) },
    fsToggle: { present: !!fs, rect: R(fs), label: attr(fs, 'data-cluster-fs-label'), text: txt(fs, 40) },
    nodes: nodes,
    nodeCount: nodes.length,
    rootNode: nodes.find(n => n.role === 'root') || null,
    cards: cards,
    cardText: txt(card, 700),
    detail: {
      errorNote: !!errNote, errorText: txt(errNote, 300),
      loading: !!loadNote,
      taskEmpty: !!taskEmpty, taskEmptyText: txt(taskEmpty, 300),
      taskText: txt(taskBody, 400),
      outPlaceholder: !!outPlaceholder, outPlaceholderText: txt(outPlaceholder, 300),
      outText: txt(outBody, 400),
      termination: txt(terminationField, 300),
      cardRect: R(card)
    },
    modal: { open: !!modal, text: txt(modal, 600),
             activityUnknown: attr(modal, 'data-terminate-activity-unknown'),
             subtreeActive: attr(modal, 'data-terminate-subtree-active'),
             confirmRect: R(confirm), confirmText: txt(confirm, 40) },
    actions: actions,
    bodyHasReadFail: body.indexOf('读取失败') >= 0,
    bodyHasTokens: body.indexOf('Tokens:') >= 0,
    bodyHasUnavailable: /读取失败|不可用|unavailable/i.test(body)
  };
})()
"""

PTR_INSTALL_JS = r"""
(() => {
  try {
    if (window.__r17f_ptr_off) { try { window.__r17f_ptr_off(); } catch (e) {} }
    window.__r17f_ptr = [];
    const rec = (type) => (e) => {
      try {
        const el = e.target;
        if (window.__r17f_ptr.length < 80) window.__r17f_ptr.push({
          type: type, isTrusted: e.isTrusted === true,
          x: Math.round(e.clientX || 0), y: Math.round(e.clientY || 0),
          tag: el && el.tagName ? el.tagName : null,
          clusterNode: el && el.closest ? (el.closest('[data-cluster-node]') || {}).getAttribute
            ? (el.closest('[data-cluster-node]') || {}).getAttribute('data-cluster-node') : null : null,
          action: el && el.closest && el.closest('[data-cluster-action]')
            ? el.closest('[data-cluster-action]').getAttribute('data-cluster-action') : null,
          t: performance.timeOrigin + performance.now()
        });
      } catch (e) {}
    };
    const pd = rec('pointerdown'), cl = rec('click');
    document.addEventListener('pointerdown', pd, true);
    document.addEventListener('click', cl, true);
    window.__r17f_ptr_off = () => {
      document.removeEventListener('pointerdown', pd, true);
      document.removeEventListener('click', cl, true);
    };
    return {ok: true, timeOrigin: performance.timeOrigin};
  } catch (e) { return {ok: false, error: String(e && e.message || e)}; }
})()
"""

PTR_READ_JS = r"""
(() => {
  try { return {ok: true, n: (window.__r17f_ptr || []).length,
                items: (window.__r17f_ptr || []).slice(), timeOrigin: performance.timeOrigin}; }
  catch (e) { return {ok: false, error: String(e && e.message || e)}; }
})()
"""


def rect_js(selector: str, pad: int = 0) -> str:
    return r"""
(() => {
  const el = document.querySelector(%s);
  if (!el) return {ok: false, reason: 'not_found'};
  const r = el.getBoundingClientRect();
  if (!r.width || !r.height) return {ok: false, reason: 'zero_rect',
    rect: {x: r.x, y: r.y, w: r.width, h: r.height}};
  const cx = r.x + r.width / 2, cy = r.y + r.height / 2;
  const inView = cx >= 0 && cy >= 0 && cx <= window.innerWidth && cy <= window.innerHeight;
  if (!inView) {
    try { el.scrollIntoView({block: 'center', inline: 'center'}); } catch (e) {}
  }
  const r2 = el.getBoundingClientRect();
  return {ok: true, cx: r2.x + r2.width / 2, cy: r2.y + r2.height / 2,
          x: r2.x, y: r2.y, w: r2.width, h: r2.height,
          inView: (r2.x + r2.width / 2) >= 0 && (r2.y + r2.height / 2) >= 0
                  && (r2.x + r2.width / 2) <= window.innerWidth
                  && (r2.y + r2.height / 2) <= window.innerHeight,
          tag: el.tagName, text: String(el.innerText || el.textContent || '').slice(0, 60)};
})()
""" % json.dumps(selector)


async def snap(cdp: C.Cdp) -> dict:
    return await cdp.eval(SNAP_JS, timeout=8) or {}


async def ptr_install(cdp: C.Cdp) -> dict:
    return await cdp.eval(PTR_INSTALL_JS, timeout=6) or {}


async def ptr_read(cdp: C.Cdp) -> dict:
    return await cdp.eval(PTR_READ_JS, timeout=6) or {}


async def click_real(cdp: C.Cdp, selector: str, note: str = "", timeout: float = 8.0) -> dict:
    """Real trusted pointer click at the element centre. Records rect + read-back."""
    out = {"note": note, "selector": selector, "ok": False,
           "t_before": now_ms(), "events": None}
    try:
        r = await cdp.eval(rect_js(selector), timeout=4) or {}
    except Exception as exc:  # noqa: BLE001
        out.update(reason="rect_eval_error", error="%s:%s" % (type(exc).__name__, str(exc)[:160]))
        return out
    out["rect"] = r
    if not r.get("ok"):
        out.update(reason=r.get("reason") or "no_rect")
        return out
    if not r.get("inView"):
        out.update(reason="not_in_view")
        return out
    x, y = float(r["cx"]), float(r["cy"])
    try:
        await cdp.cmd("Input.dispatchMouseEvent",
                      {"type": "mouseMoved", "x": x, "y": y, "button": "none", "clickCount": 0},
                      timeout=timeout)
        await cdp.cmd("Input.dispatchMouseEvent",
                      {"type": "mousePressed", "x": x, "y": y, "button": "left",
                       "buttons": 1, "clickCount": 1}, timeout=timeout)
        await cdp.cmd("Input.dispatchMouseEvent",
                      {"type": "mouseReleased", "x": x, "y": y, "button": "left",
                       "buttons": 0, "clickCount": 1}, timeout=timeout)
    except Exception as exc:  # noqa: BLE001
        out.update(reason="dispatch_error", error="%s:%s" % (type(exc).__name__, str(exc)[:160]))
        return out
    out.update(ok=True, t_after=now_ms(), xy=[x, y])
    return out


async def click_dom(cdp: C.Cdp, selector: str, note: str = "") -> dict:
    """Contrast arm ONLY: DOM el.click() (not a trusted pointer)."""
    js = ("(()=>{const e=document.querySelector(%s);if(!e)return{ok:false,reason:'not_found'};"
          "try{e.click();return{ok:true,t:performance.timeOrigin+performance.now()};}"
          "catch(x){return{ok:false,reason:String(x&&x.message||x)}};})()" % json.dumps(selector))
    v = await cdp.eval(js, timeout=6)
    return {"note": note, "selector": selector, "dom_click": v}


def node_rect_js(selector: str) -> str:
    """Click point for a cluster node anchor.

    FACT (dev-77, 2026-11-21): the `[data-cluster-node]` NodeWrap has a 0x0 own
    rect; the visible cube is an absolutely positioned SVG child. A DOM `.click()`
    bypasses hit-testing, a real pointer cannot hit a 0x0 box. Resolve a point that
    actually hit-tests inside the anchor (elementFromPoint descendant check).
    """
    return r"""
(() => {
  const el = document.querySelector(%s);
  if (!el) return {ok: false, reason: 'not_found'};
  const own = el.getBoundingClientRect();
  const probe = (x, y) => {
    if (x < 0 || y < 0 || x > window.innerWidth || y > window.innerHeight) return null;
    const hit = document.elementFromPoint(x, y);
    return (hit && (hit === el || el.contains(hit))) ? hit : null;
  };
  const anchorX = own.width ? own.x + own.width / 2 : own.x;
  const anchorY = own.height ? own.y + own.height / 2 : own.y;
  let hit = probe(anchorX, anchorY);
  let point = {x: anchorX, y: anchorY, basis: 'own_rect'};
  if (!hit) {
    const kids = Array.from(el.querySelectorAll('*'));
    for (const k of kids) {
      const r = k.getBoundingClientRect();
      if (r.width > 4 && r.height > 4) {
        const h = probe(r.x + r.width / 2, r.y + r.height / 2);
        if (h) { hit = h; point = {x: r.x + r.width / 2, y: r.y + r.height / 2, basis: 'child_rect',
                                   childTag: k.tagName}; break; }
      }
    }
  }
  return {ok: !!hit, ownRect: {x: own.x, y: own.y, w: own.width, h: own.height},
          point: point,
          hit: hit ? {tag: hit.tagName, inAnchor: true,
                      cls: String(hit.getAttribute('class') || '').slice(0, 60)} : null,
          reason: hit ? null : 'no_hit_in_anchor'};
})()
""" % json.dumps(selector)


async def click_node_real(cdp: C.Cdp, node_id: str, note: str = "") -> dict:
    out = {"note": note, "node_id": node_id, "ok": False, "t_before": now_ms()}
    sel = '[data-cluster-node="%s"]' % node_id
    try:
        r = await cdp.eval(node_rect_js(sel), timeout=5) or {}
    except Exception as exc:  # noqa: BLE001
        out.update(reason="rect_eval_error", error="%s:%s" % (type(exc).__name__, str(exc)[:160]))
        return out
    out["rect"] = r
    if not r.get("ok"):
        out.update(reason=r.get("reason") or "no_hit_in_anchor")
        return out
    x, y = float(r["point"]["x"]), float(r["point"]["y"])
    try:
        await cdp.cmd("Input.dispatchMouseEvent",
                      {"type": "mouseMoved", "x": x, "y": y, "button": "none", "clickCount": 0},
                      timeout=8.0)
        await cdp.cmd("Input.dispatchMouseEvent",
                      {"type": "mousePressed", "x": x, "y": y, "button": "left",
                       "buttons": 1, "clickCount": 1}, timeout=8.0)
        await cdp.cmd("Input.dispatchMouseEvent",
                      {"type": "mouseReleased", "x": x, "y": y, "button": "left",
                       "buttons": 0, "clickCount": 1}, timeout=8.0)
    except Exception as exc:  # noqa: BLE001
        out.update(reason="dispatch_error", error="%s:%s" % (type(exc).__name__, str(exc)[:160]))
        return out
    out.update(ok=True, t_after=now_ms(), xy=[x, y])
    return out


def rect_text_js(text: str, tag: str = "button") -> str:
    return r"""
(() => {
  const want = %s;
  const els = Array.from(document.querySelectorAll(%s));
  const el = els.find(e => String(e.innerText || '').trim().indexOf(want) >= 0);
  if (!el) return {ok: false, reason: 'not_found'};
  const r = el.getBoundingClientRect();
  if (!r.width || !r.height) return {ok: false, reason: 'zero_rect'};
  return {ok: true, cx: r.x + r.width / 2, cy: r.y + r.height / 2,
          x: r.x, y: r.y, w: r.width, h: r.height,
          text: String(el.innerText || '').slice(0, 40)};
})()
""" % (json.dumps(text), json.dumps(tag))


async def click_real_text(cdp: C.Cdp, text: str, note: str = "", tag: str = "button") -> dict:
    out = {"note": note, "text": text, "ok": False, "t_before": now_ms()}
    try:
        r = await cdp.eval(rect_text_js(text, tag), timeout=5) or {}
    except Exception as exc:  # noqa: BLE001
        out.update(reason="rect_eval_error", error="%s:%s" % (type(exc).__name__, str(exc)[:160]))
        return out
    out["rect"] = r
    if not r.get("ok"):
        out.update(reason=r.get("reason") or "no_rect")
        return out
    x, y = float(r["cx"]), float(r["cy"])
    try:
        await cdp.cmd("Input.dispatchMouseEvent",
                      {"type": "mouseMoved", "x": x, "y": y, "button": "none", "clickCount": 0},
                      timeout=8.0)
        await cdp.cmd("Input.dispatchMouseEvent",
                      {"type": "mousePressed", "x": x, "y": y, "button": "left",
                       "buttons": 1, "clickCount": 1}, timeout=8.0)
        await cdp.cmd("Input.dispatchMouseEvent",
                      {"type": "mouseReleased", "x": x, "y": y, "button": "left",
                       "buttons": 0, "clickCount": 1}, timeout=8.0)
    except Exception as exc:  # noqa: BLE001
        out.update(reason="dispatch_error", error="%s:%s" % (type(exc).__name__, str(exc)[:160]))
        return out
    out.update(ok=True, t_after=now_ms(), xy=[x, y])
    return out


async def select_session(cdp: C.Cdp, cherry_id: str, budget_s: float = 12.0) -> dict:
    sel = '[data-testid="session-item-%s"]' % cherry_id
    c = await click_real(cdp, sel, "select session")
    if not c.get("ok"):
        return {"ok": False, "click": c, "reason": "sidebar_item_not_clickable"}
    t0 = time.monotonic()
    last = {}
    while time.monotonic() - t0 < budget_s:
        await asyncio.sleep(0.25)
        last = await snap(cdp)
        if ("session-item-%s" % cherry_id) in (last.get("selectedSidebar") or []):
            return {"ok": True, "click": c,
                    "waited_ms": round((time.monotonic() - t0) * 1000, 1)}
    return {"ok": False, "click": c, "selected": last.get("selectedSidebar")}


async def new_session(cdp: C.Cdp, budget_s: float = 15.0) -> dict:
    before = await snap(cdp)
    prev = list(before.get("selectedSidebar") or [])
    c = await click_real_text(cdp, "添加会话", "new session")
    if not c.get("ok"):
        c = await click_real_text(cdp, "新建会话", "new session(alt)")
    t0 = time.monotonic()
    last = before
    while time.monotonic() - t0 < budget_s:
        await asyncio.sleep(0.25)
        last = await snap(cdp)
        cur = list(last.get("selectedSidebar") or [])
        if cur and cur != prev and (last.get("textarea") or {}).get("present"):
            return {"ok": True, "click": c, "before_selected": prev, "after_selected": cur,
                    "waited_ms": round((time.monotonic() - t0) * 1000, 1)}
    return {"ok": False, "click": c, "before_selected": prev,
            "after_selected": last.get("selectedSidebar"),
            "waited_ms": round((time.monotonic() - t0) * 1000, 1)}


async def type_and_enter(cdp: C.Cdp, text: str) -> dict:
    focus = await cdp.eval(r"""
(() => {
  const areas = Array.from(document.querySelectorAll('textarea'));
  const ta = areas.find(t => (t.getAttribute('placeholder') || '').includes('输入消息'))
    || areas.find(t => (t.getAttribute('placeholder') || '').includes('输入'))
    || areas.find(t => !t.disabled && !t.readOnly) || areas[0] || null;
  if (!ta) return {ok: false, reason: 'no_textarea'};
  ta.focus();
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, '');
  ta.dispatchEvent(new Event('input', {bubbles: true}));
  return {ok: true, disabled: !!ta.disabled, readOnly: !!ta.readOnly};
})()
""", timeout=6) or {}
    if not focus.get("ok"):
        return {"ok": False, "focus": focus}
    await cdp.cmd("Input.insertText", {"text": text}, timeout=15.0)
    await asyncio.sleep(0.2)
    before = await cdp.eval(C.COMPOSER_STATE_JS, timeout=5) or {}
    for kind, extra in (("rawKeyDown", {"text": "\r", "unmodifiedText": "\r"}),
                        ("char", {"text": "\r", "unmodifiedText": "\r"}),
                        ("keyUp", {})):
        params = {"type": kind, "key": "Enter", "code": "Enter",
                  "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13}
        params.update(extra)
        await cdp.cmd("Input.dispatchKeyEvent", params, timeout=15.0)
    await asyncio.sleep(0.4)
    after = await cdp.eval(C.COMPOSER_STATE_JS, timeout=5) or {}
    return {"ok": True, "focus": focus, "before": before, "after": after}


async def wait_until(cdp: C.Cdp, pred, budget_s: float = 10.0, interval: float = 0.15):
    t0 = time.monotonic()
    last = None
    while time.monotonic() - t0 < budget_s:
        last = await snap(cdp)
        try:
            if pred(last):
                return {"ok": True, "snap": last, "waited_ms": round((time.monotonic() - t0) * 1000, 1)}
        except Exception:  # noqa: BLE001
            pass
        await asyncio.sleep(interval)
    return {"ok": False, "snap": last, "waited_ms": round((time.monotonic() - t0) * 1000, 1)}


# ---------------------------------------------------------------- DB / layer reads
def db_ro(path: str) -> sqlite3.Connection:
    return sqlite3.connect("file:%s?mode=ro" % path.replace("\\", "/"), uri=True)


def cherry_row(cherry_id: str) -> dict | None:
    if not cherry_id or not os.path.isfile(CHERRY_DB):
        return None
    c = db_ro(CHERRY_DB)
    try:
        row = c.execute(
            "SELECT id, agent_session_id, parent_session_id, created_at, updated_at, model "
            "FROM sessions WHERE id=?", (cherry_id,)).fetchone()
        if not row:
            return None
        return {"cherry": row[0], "kernel": row[1], "parent": row[2],
                "created_at": row[3], "updated_at": row[4], "model": row[5]}
    finally:
        c.close()


def cherry_by_kernel(kernel_id: str) -> dict | None:
    if not kernel_id or not os.path.isfile(CHERRY_DB):
        return None
    c = db_ro(CHERRY_DB)
    try:
        row = c.execute(
            "SELECT id, agent_session_id, parent_session_id, created_at, updated_at "
            "FROM sessions WHERE agent_session_id=?", (kernel_id,)).fetchone()
        if not row:
            return None
        return {"cherry": row[0], "kernel": row[1], "parent": row[2],
                "created_at": row[3], "updated_at": row[4]}
    finally:
        c.close()


def newest_cherry_row(since_ms: int) -> dict | None:
    if not os.path.isfile(CHERRY_DB):
        return None
    c = db_ro(CHERRY_DB)
    try:
        rows = c.execute(
            "SELECT id, agent_session_id, parent_session_id, created_at, updated_at "
            "FROM sessions ORDER BY updated_at DESC LIMIT 12").fetchall()
    finally:
        c.close()
    for r in rows:
        try:
            ts = time.mktime(time.strptime(r[4][:19], "%Y-%m-%dT%H:%M:%S")) * 1000
        except Exception:  # noqa: BLE001
            continue
        if ts >= since_ms - 5000:
            return {"cherry": r[0], "kernel": r[1], "parent": r[2],
                    "created_at": r[3], "updated_at": r[4]}
    return None


def kernel_terminal(kernel_id: str) -> dict:
    """Kernel truth: session.terminal event + event_run_terminal row + turn event counts."""
    out = {"kernel_id": kernel_id, "terminal": None, "run_terminal": None,
           "session_created": 0, "user_msgs": 0, "assistant_msgs": 0,
           "tool_calls": 0, "tool_results": 0,
           "last_event_at_ms": None, "interrupt_id": None}
    if not kernel_id or not os.path.isfile(KERNEL_DB):
        out["error"] = "kernel_db_missing"
        return out
    c = db_ro(KERNEL_DB)
    try:
        row = c.execute(
            "SELECT event_id, seq, data, appended_at_ms FROM event "
            "WHERE aggregate_id=? AND type='session.terminal' ORDER BY seq DESC LIMIT 1",
            (kernel_id,)).fetchone()
        if row:
            try:
                data = json.loads(row[2] or "{}")
            except Exception:  # noqa: BLE001
                data = {}
            out["terminal"] = {
                "event_id": row[0], "seq": row[1], "appended_at_ms": row[3],
                "confirmed_at_ms": row[3],
                "reason": data.get("reason"),
                "terminal_seq": data.get("terminal_seq"),
                "terminal_id": data.get("terminal_id"),
                "final_message_id": data.get("final_message_id"),
                "interrupt_id": data.get("interrupt_id"),
            }
            out["interrupt_id"] = data.get("interrupt_id")
        try:
            rt = c.execute(
                "SELECT run_start_seq, terminal_seq, terminal_event_id FROM event_run_terminal "
                "WHERE aggregate_id=?", (kernel_id,)).fetchone()
            if rt:
                out["run_terminal"] = {"run_start_seq": rt[0], "terminal_seq": rt[1],
                                       "terminal_event_id": rt[2]}
        except Exception as exc:  # noqa: BLE001
            out["run_terminal_error"] = str(exc)[:120]
        for typ, key in (("session.created", "session_created"),
                         ("message.user", "user_msgs"),
                         ("message.assistant", "assistant_msgs"),
                         ("tool.call", "tool_calls"),
                         ("tool.result", "tool_results")):
            n = c.execute("SELECT COUNT(*) FROM event WHERE aggregate_id=? AND type=?",
                          (kernel_id, typ)).fetchone()[0]
            out[key] = int(n or 0)
        last = c.execute("SELECT MAX(appended_at_ms) FROM event WHERE aggregate_id=?",
                         (kernel_id,)).fetchone()
        out["last_event_at_ms"] = last[0] if last else None
    finally:
        c.close()
    return out


def bridge_state(kernel_id: str) -> dict:
    r = http_json("GET", "%s/api/session/%s/state" % (BRIDGE, kernel_id), timeout=8)
    return {"code": r.get("code"), "json": r.get("json"),
            "error": r.get("error"), "body": (r.get("body") or "")[:300]}


def bridge_messages(kernel_id: str) -> dict:
    r = http_json("GET", "%s/api/session/%s/message" % (BRIDGE, kernel_id), timeout=8)
    j = r.get("json")
    n = None
    if isinstance(j, list):
        n = len(j)
    elif isinstance(j, dict):
        for k in ("messages", "data", "items"):
            if isinstance(j.get(k), list):
                n = len(j[k])
                break
    return {"code": r.get("code"), "n": n, "error": r.get("error"),
            "body": (r.get("body") or "")[:300]}


def kernel_health() -> dict:
    r = http_json("GET", "%s/api/health" % KERNEL, timeout=6)
    j = r.get("json")
    return {"code": r.get("code"), "healthy": (j or {}).get("healthy"),
            "ready": (j or {}).get("ready"), "pid": (j or {}).get("pid"),
            "instance_id": (j or {}).get("instance_id")}


def kernel_runtime_session(kernel_id: str) -> dict:
    """Kernel PROCESS truth (not the historical DB): does this session exist now?"""
    r = http_json("GET", "%s/session/%s" % (KERNEL, kernel_id), timeout=6)
    return {"code": r.get("code"), "exists": r.get("code") == 200,
            "error": r.get("error")}


def kernel_state(kernel_id: str) -> dict:
    """Direct kernel SessionStateView (`/session/:id/state`) — bypasses the bridge."""
    r = http_json("GET", "%s/session/%s/state" % (KERNEL, kernel_id), timeout=6)
    j = r.get("json") if isinstance(r.get("json"), dict) else None
    return {"code": r.get("code"), "json": j, "error": r.get("error"),
            "body": (r.get("body") or "")[:300]}


def kernel_first_session(since_ms: int) -> dict | None:
    """Earliest kernel session.created after `since_ms` (the root of the new turn)."""
    if not os.path.isfile(KERNEL_DB):
        return None
    c = db_ro(KERNEL_DB)
    try:
        row = c.execute(
            "SELECT aggregate_id, event_id, appended_at_ms FROM event "
            "WHERE type='session.created' AND appended_at_ms>=? "
            "ORDER BY appended_at_ms ASC LIMIT 1", (int(since_ms),)).fetchone()
        if not row:
            return None
        return {"kernel": row[0], "event_id": row[1], "created_at_ms": row[2]}
    finally:
        c.close()


def kernel_latest_session(since_ms: int) -> dict | None:
    """Newest kernel session.created after `since_ms` (kernel truth DB, read-only)."""
    if not os.path.isfile(KERNEL_DB):
        return None
    c = db_ro(KERNEL_DB)
    try:
        row = c.execute(
            "SELECT aggregate_id, event_id, appended_at_ms, data FROM event "
            "WHERE type='session.created' AND appended_at_ms>=? "
            "ORDER BY appended_at_ms DESC LIMIT 1", (int(since_ms),)).fetchone()
        if not row:
            return None
        try:
            data = json.loads(row[3] or "{}")
        except Exception:  # noqa: BLE001
            data = {}
        return {"kernel": row[0], "event_id": row[1], "created_at_ms": row[2],
                "agent": data.get("agent"), "data": data}
    finally:
        c.close()


def bridge_health() -> dict:
    r = http_json("GET", "%s/healthz" % BRIDGE, timeout=6)
    j = r.get("json") or {}
    d = j.get("data") if isinstance(j.get("data"), dict) else j
    return {"code": r.get("code"), "kernelChannel": (d or {}).get("kernelChannel"),
            "kernelBaseUrl": (d or {}).get("kernelBaseUrl"),
            "pid": (d or {}).get("pid"),
            "counters": (d or {}).get("bridgeCounters")}


def probe_pid_alive(pid) -> bool:
    try:
        import subprocess
        out = subprocess.run(["tasklist", "/FI", "PID eq %s" % int(pid), "/FO", "CSV", "/NH"],
                             capture_output=True, text=True, timeout=8,
                             creationflags=0x08000000)
        return "No tasks" not in (out.stdout or "") and str(int(pid)) in (out.stdout or "")
    except Exception:  # noqa: BLE001
        return False


def write_json(path: str, payload) -> str:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
    return path


def progress(event: str, **kw) -> None:
    line = "PROGRESS " + json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                                     "event": event, **kw}, ensure_ascii=False)
    print(line, flush=True)
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if path:
        try:
            with open(path, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except OSError:
            pass


def phase(name: str, status: str, detail: dict | None = None) -> None:
    """Append one phase line to phases.jsonl when the adapter provided a dir."""
    d = os.environ.get("R17F_EVIDENCE_DIR") or os.environ.get("TEST_EVIDENCE_DIR")
    if not d:
        return
    try:
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "phases_script.jsonl"), "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"stage": name, "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                                 "status": status, "detail": detail or {}},
                                ensure_ascii=False) + "\n")
    except OSError:
        pass
