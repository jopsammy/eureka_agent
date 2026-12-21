# -*- coding: utf-8 -*-
"""F18 B2c 公共：锁获取（≤120s 超时）/ 目标会话就位 / 截图 / 证据覆写。"""
import asyncio
import base64
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "f16_live"))
sys.path.insert(0, os.path.join(HERE, "f16_live", "pw_probe"))

from e1_cdp_lib import log  # noqa: E402
from e2_human_input import cdp_lock  # noqa: E402
from f18_b2_lib import INSTALL_TRUST_JS  # noqa: E402

TARGET = "session_1790511177578_y9ic1nt3d"
ALT = "session_1791118518465_sdseqj234"

GET_ACTIVE = "(window.store.getState().runtime.chat.activeSessionIdMap[window.store.getState().runtime.chat.activeAgentId] || null)"


def switch_js(sid):
    return ("(() => { window.store.dispatch({ type: 'runtime/setActiveSessionIdAction', payload: "
            "{ agentId: window.store.getState().runtime.chat.activeAgentId, sessionId: '%s' } }); return true; })()" % sid)


DLIST_STATE_JS = r"""(() => {
  const sec = document.querySelector('[data-testid="delegated-section"]');
  if (!sec) return { found: false };
  let list = null;
  for (const el of sec.querySelectorAll('div')) {
    if (el.scrollHeight > el.clientHeight + 10 && el.clientHeight > 30) { list = el; break; }
  }
  if (!list) return { found: false };
  const lr = list.getBoundingClientRect();
  const roles = sec.querySelectorAll('[data-delegation-key]');
  const last = roles.length ? roles[roles.length - 1].getBoundingClientRect() : null;
  const fold = sec.querySelector('[data-delegation-fold-key]');
  const fr = fold ? fold.getBoundingClientRect() : null;
  return { found: true, sh: list.scrollHeight, ch: list.clientHeight, st: list.scrollTop,
           listX: Math.round(lr.x + lr.width / 2), listY: Math.round(lr.y + lr.height / 2),
           itemCount: roles.length,
           lastRect: last ? { top: Math.round(last.top), bottom: Math.round(last.bottom), h: Math.round(last.height) } : null,
           fold: fold ? { omitted: fold.getAttribute('data-delegation-omitted'),
                          text: (fold.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 50),
                          top: Math.round(fr.top), h: Math.round(fr.height),
                          x: Math.round(fr.x + fr.width / 2), y: Math.round(fr.y + fr.height / 2) } : null,
           vh: innerHeight };
})()"""

DLIST_SCROLL_BOTTOM_JS = r"""(() => {
  const sec = document.querySelector('[data-testid="delegated-section"]');
  if (!sec) return -1;
  let list = null;
  for (const el of sec.querySelectorAll('div')) {
    if (el.scrollHeight > el.clientHeight + 10 && el.clientHeight > 30) { list = el; break; }
  }
  if (!list) return -1;
  const before = list.scrollTop;
  list.scrollTop = list.scrollHeight;
  list.dispatchEvent(new Event('scroll', { bubbles: true }));
  return list.scrollTop - before;
})()"""

SUBVIEW_JS = r"""(() => {
  const qa = (s) => Array.from(document.querySelectorAll(s));
  const readonly = qa('*').filter(e => e.children.length === 0 && (e.textContent || '').trim() === '只读视图').length;
  let subviewBack = 0;
  for (const b of qa('[title="返回主会话"]')) {
    let p = b, inSub = false;
    for (let i = 0; i < 6 && p; i++) { p = p.parentElement; if (p && /只读视图/.test(p.textContent || '')) { inSub = true; break; } }
    if (inSub) subviewBack++;
  }
  return { readonlyBadge: readonly, subviewBack,
           anyBackBtn: qa('[title="返回主会话"]').length,
           deadBackInList: qa('[data-delegation-role] [title="返回主会话"]').length,
           inputbar: qa('textarea').length, viewInDelegation: qa('button').filter(b => /在委派区查看/.test(b.textContent || '')).length };
})()"""

FIRST_DELEG_ITEM_JS = r"""(() => {
  const e = document.querySelector('[data-delegation-key]');
  if (!e) return { found: false };
  const r = e.getBoundingClientRect();
  return { found: true, key: e.getAttribute('data-delegation-key'), x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) };
})()"""

SUBVIEW_BACK_XY_JS = r"""(() => {
  for (const b of document.querySelectorAll('[title="返回主会话"]')) {
    let p = b, inSub = false;
    for (let i = 0; i < 6 && p; i++) { p = p.parentElement; if (p && /只读视图/.test(p.textContent || '')) { inSub = true; break; } }
    if (inSub) { const r = b.getBoundingClientRect(); return { found: true, x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) }; }
  }
  return { found: false };
})()"""

ITEM_COUNT = "document.querySelectorAll('[data-delegation-key]').length"


class LockTimeout(Exception):
    pass


async def acquire_lock(name, expected, wait=120):
    lock = cdp_lock(name, expected_seconds=expected)
    try:
        await asyncio.wait_for(lock.__aenter__(), timeout=wait)
    except asyncio.TimeoutError:
        raise LockTimeout(name)
    return lock


async def ensure_target(cdp, fold_collapsed=True):
    """store ✓ + #/agents ✓ + active==TARGET + 委派区在场。fold_collapsed=True 时若残留 expanded 态则切走切回复位。"""
    t0 = time.monotonic()
    while time.monotonic() - t0 < 25:
        try:
            v = await cdp.eval_js("(() => ({ store: !!window.store, hash: location.hash, ob: localStorage.getItem('onboarding-completed') }))()", timeout=10)
            if v.get("store") and v.get("hash") == "#/agents" and v.get("ob") == "true":
                break
            if v.get("store") and v.get("hash") != "#/agents":
                await cdp.eval_js("location.hash = '#/agents'", timeout=10)
        except Exception:
            pass
        await asyncio.sleep(1.0)
    await cdp.eval_js(INSTALL_TRUST_JS, timeout=10)
    for _ in range(12):
        n_tabs = await cdp.eval_js("Array.from(document.querySelectorAll('[data-rfd-drag-handle-draggable-id]')).filter(e => /^session_\\d+_/.test(e.getAttribute('data-rfd-drag-handle-draggable-id') || '')).length")
        if not n_tabs:
            tab = await cdp.eval_js(r"""(() => { const b = Array.from(document.querySelectorAll('button')).find(x => (x.textContent || '').trim() === '会话'); if (!b) return null; const r = b.getBoundingClientRect(); return { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) }; })()""")
            if tab:
                await cdp.send("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": tab["x"], "y": tab["y"]}, timeout=8)
                await cdp.send("Input.dispatchMouseEvent", {"type": "mousePressed", "x": tab["x"], "y": tab["y"], "button": "left", "clickCount": 1}, timeout=8)
                await cdp.send("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": tab["x"], "y": tab["y"], "button": "left", "clickCount": 1}, timeout=8)
                await asyncio.sleep(1.2)
                continue
        if (await cdp.eval_js(GET_ACTIVE)) != TARGET:
            await cdp.eval_js(switch_js(TARGET))
            await asyncio.sleep(1.0)
        st = await cdp.eval_js(DLIST_STATE_JS)
        if st.get("found") and st.get("itemCount", 0) > 0 and (await cdp.eval_js(GET_ACTIVE)) == TARGET:
            if fold_collapsed and st.get("itemCount", 0) >= 12:
                await cdp.eval_js(switch_js(ALT))
                await asyncio.sleep(1.0)
                await cdp.eval_js(switch_js(TARGET))
                await asyncio.sleep(1.2)
                continue
            return st
        await asyncio.sleep(1.0)
    return None


async def shot(cdp, name):
    res = await cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 60}, timeout=12)
    data = res.get("data") or ""
    path = os.path.join(HERE, f"f18_b2c_{name}.jpg")
    with open(path, "wb") as f:
        f.write(base64.b64decode(data))
    log(f"[shot] {path} ({len(data)} b64)")
    return {"path": os.path.basename(path), "bytes": len(data)}


def dump_ev(case, ev):
    path = os.path.join(HERE, f"f18_b2c_{case}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(ev, f, ensure_ascii=False, indent=1)
    log(f"[evidence] {path}")
