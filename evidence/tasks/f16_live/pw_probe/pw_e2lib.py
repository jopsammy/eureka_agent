# -*- coding: utf-8 -*-
"""E2·playwright 版共享库：真实输入点击/键入 + 状态锚点 + I7 快照 + 核侧取证。

与既有 e2_*.py（CDP/JS 轨）的关系：同断言、同锚点、同证据格式；输入轨换为 playwright
真实输入（CDP Input 域之上，事件 isTrusted=true）。只读复用 e2_human_input 的 cdp_lock。
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))  # f16_live/

from pw_lib import (core_find_needle, db_core_id, dump_evidence, ev, log,  # noqa: E402,F401
                    pw_connect, snap_diff, snapshot, trust_summary,
                    INSTALL_TRUST_PROBE_JS, GET_TRUST_EVENTS_JS, SNAPSHOT_JS)

from e2_human_input import cdp_lock  # noqa: E402,F401

# 目标会话（有核 id + 3 个委派子会话；与既有 E2 复现同目标）
TARGET_SESSION = "session_1791118518465_sdseqj234"
# W6-G1g (D-T5): the agents input-bar copy drifts across builds. The current live
# dev instance renders "发送消息，按 Enter 发送 - @ 选择路径，/ 选择命令" (observed in
# w6_g1f B03-D08), while an older build used "在这里输入消息，按 Enter 发送 - ...".
# Match either revision (CSS selector list works for both querySelector and Playwright
# locator), so the instrument no longer depends on one product revision.
TA_SEL = ('textarea[placeholder*="发送消息"], '
          'textarea[placeholder*="在这里输入消息"], '
          'textarea[placeholder*="输入消息"]')

GET_ACTIVE_JS = r"""(() => {
  const st = window.store.getState();
  const chat = (st.runtime && st.runtime.chat) || {};
  const m = chat.activeSessionIdMap || {};
  const agentId = chat.activeAgentId;
  return { agentId, sessionId: agentId ? m[agentId] : null, map: m };
})()"""

SUBVIEW_STATE_JS = r"""(() => {
  const q = (s) => document.querySelector(s);
  const qa = (s) => Array.from(document.querySelectorAll(s));
  const readonly = qa('*').filter(e => e.children.length === 0 && (e.textContent || '').trim() === '只读视图').length;
  let subviewBack = 0;
  for (const b of qa('[title="返回主会话"]')) {
    let p = b; let inSub = false;
    for (let i = 0; i < 6 && p; i++) { p = p.parentElement; if (p && /只读视图/.test(p.textContent || '')) { inSub = true; break; } }
    if (inSub) subviewBack++;
  }
  const deadBtns = qa('[data-delegation-role] [title="返回主会话"]').length;
  const viewInDelegation = qa('button').filter(b => /在委派区查看/.test(b.textContent || '')).length;
  const stopChild = qa('[title="停止核验"]').length;
  return { readonlyBadge: readonly, subviewBack, deadBtns, viewInDelegation, stopChild,
           inputbar: qa('textarea').length };
})()"""

LOADING_STATE_JS = r"""(() => {
  const pause = document.querySelector('svg.lucide-circle-pause');
  const sendI = document.querySelector('i.icon-ic_send');
  const st = window.store.getState();
  const lm = (st.runtime && st.runtime.loadingMap) || {};
  const loadingTrue = Object.entries(lm).filter(([k, v]) => !!v).map(([k]) => k);
  return { pauseBtn: !!pause, sendDisabled: sendI ? sendI.getAttribute('aria-disabled') : null,
           loadingTrue };
})()"""

GROUP_STATE_JS = r"""(() => {
  const g = document.querySelector('[data-gov-block="delegation-group"]');
  if (!g) return { group: 0 };
  return {
    group: 1,
    total: g.getAttribute('data-delegation-total'),
    running: g.getAttribute('data-delegation-running'),
    done: g.getAttribute('data-delegation-done'),
    failed: g.getAttribute('data-delegation-failed'),
    activeItems: g.querySelectorAll('.ant-collapse-item-active').length,
    sections: g.querySelectorAll('[data-delegation-section]').length,
    sectionHeaders: g.querySelectorAll('[data-delegation-section-header]').length,
    blocks: g.querySelectorAll('[data-gov-block="delegated-block"]').length,
    viewInDelegation: Array.from(g.querySelectorAll('button')).filter(b => /在委派区查看/.test(b.textContent || '')).length,
  };
})()"""

BLOCK_STATE_JS = r"""(() => {
  const bs = Array.from(document.querySelectorAll('[data-gov-block="delegated-block"]'));
  return bs.slice(0, 5).map(b => ({
    active: b.querySelectorAll('.ant-collapse-item-active').length,
    detailRows: b.querySelectorAll('[class*="DetailRow"], [class*="EmptyDetail"]').length,
    head: (b.textContent || '').replace(/\s+/g, ' ').slice(0, 60),
  }));
})()"""

SESSION_ITEMS_JS = r"""(() => Array.from(document.querySelectorAll('[data-rfd-drag-handle-draggable-id]'))
  .map(e => ({
    id: e.getAttribute('data-rfd-drag-handle-draggable-id'),
    title: e.getAttribute('title'),
    text: (e.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 40),
    active: !!e.querySelector('.active'),
    rect: (r => ({ x: r.x, y: r.y, w: r.width, h: r.height }))(e.getBoundingClientRect()),
  }))
  .filter(x => /^session_\d+_/.test(x.id || '')))()"""


async def wait_for(page, js, timeout, desc, poll=0.5):
    """轮询 page.evaluate(js) 至 truthy；超时 raise TimeoutError（三值之『超时』）。"""
    t0 = time.monotonic()
    last = None
    while True:
        el = time.monotonic() - t0
        if el > timeout:
            raise TimeoutError(f"wait_for {timeout}s: {desc} (last={json.dumps(last, ensure_ascii=False)[:200]})")
        try:
            last = await ev(page, js)
        except Exception as e:
            last = {"__err__": str(e)[:120]}
        if last:
            return last
        if el > 10 and int(el) % 10 < poll + 0.1:
            log(f"[wait] {desc} ... {el:.0f}/{timeout}s")
        await asyncio.sleep(poll)


async def click_button_text(page, text, timeout=10):
    """真实点击「trim 后文本 === text」的 button（返回 index/box；未命中 found=False）。"""
    idx = await ev(page, f"""(() => {{
      const bs = Array.from(document.querySelectorAll('button'));
      return bs.findIndex(b => (b.textContent || '').trim() === {json.dumps(text)});
    }})()""")
    if idx is None or idx < 0:
        return {"found": False, "text": text}
    loc = page.locator("button").nth(idx)
    try:
        box = await loc.bounding_box()
        await loc.click(timeout=timeout * 1000)
        return {"found": True, "index": idx, "box": box}
    except Exception as e:
        return {"found": False, "error": f"{type(e).__name__}: {e}"[:300]}


async def ensure_sessions_tab(page, timeout=15):
    """确保侧栏「会话」tab 激活（会话条目在场）。返回动作记录。"""
    n = await ev(page, "Array.from(document.querySelectorAll('[data-rfd-drag-handle-draggable-id]')).filter(e => /^session_\\d+_/.test(e.getAttribute('data-rfd-drag-handle-draggable-id') || '')).length")
    if n and n > 0:
        return {"already": True, "session_items": n}
    r = await click_button_text(page, "会话", timeout=timeout)
    if not r.get("found"):
        return {"found": False, "error": r}
    await wait_for(page,
                   "Array.from(document.querySelectorAll('[data-rfd-drag-handle-draggable-id]')).filter(e => /^session_\\d+_/.test(e.getAttribute('data-rfd-drag-handle-draggable-id') || '')).length > 0",
                   timeout=timeout, desc="sessions list items")
    return {"clicked": True, **r}


async def ensure_active_session(page, sid=TARGET_SESSION, timeout=20):
    """确保活动会话 = sid；若否，真实点击会话列表条目切换。"""
    cur = await ev(page, GET_ACTIVE_JS)
    if cur.get("sessionId") == sid:
        return {"already": True, "active": cur}
    items = await ev(page, SESSION_ITEMS_JS)
    it = next((i for i in items if i["id"] == sid), None)
    if not it:
        return {"found": False, "items": items, "active": cur}
    loc = page.locator(f'[data-rfd-drag-handle-draggable-id="{sid}"]').first
    try:
        await loc.scroll_into_view_if_needed(timeout=5000)
        await loc.click(timeout=timeout * 1000)
    except Exception as e:
        # 兜底：坐标点击
        x = it["rect"]["x"] + it["rect"]["w"] / 2
        y = it["rect"]["y"] + it["rect"]["h"] / 2
        await page.mouse.click(x, y)
    await wait_for(page,
                   f"(() => {{ const st = window.store.getState(); const c = st.runtime.chat; return c.activeSessionIdMap[c.activeAgentId] === {json.dumps(sid)}; }})()",
                   timeout=timeout, desc="active session switched")
    after = await ev(page, GET_ACTIVE_JS)
    return {"clicked": True, "item": it, "active": after}


async def install_trust_probe(page):
    return await ev(page, INSTALL_TRUST_PROBE_JS)


async def get_trust_events(page):
    return await ev(page, GET_TRUST_EVENTS_JS)


async def click_rect_of(page, finder_js, timeout=10):
    """finder_js 返回 {found:true, x, y}（元素中心）→ page.mouse.click 真实点击。"""
    info = await ev(page, finder_js)
    if not info or not info.get("found"):
        return {"found": False, "finder": finder_js[:120]}
    await page.mouse.click(info["x"], info["y"])
    return {"found": True, **info}


FIND_SUBVIEW_BACK_JS = r"""(() => {
  for (const b of document.querySelectorAll('[title="返回主会话"]')) {
    let p = b, inSub = false;
    for (let i = 0; i < 6 && p; i++) { p = p.parentElement; if (p && /只读视图/.test(p.textContent || '')) { inSub = true; break; } }
    if (inSub) { const r = b.getBoundingClientRect(); return {found: true, x: r.x + r.width / 2, y: r.y + r.height / 2}; }
  }
  return {found: false};
})()"""

FIND_DEAD_BACK_JS = r"""(() => {
  const b = document.querySelector('[data-delegation-role] [title="返回主会话"]');
  if (!b) return {found: false};
  b.scrollIntoView({ block: 'nearest' });
  const r = b.getBoundingClientRect();
  const x = r.x + r.width / 2, y = r.y + r.height / 2;
  const hitEl = document.elementFromPoint(x, y);
  const hitOk = !!hitEl && (hitEl === b || b.contains(hitEl) || hitEl.contains(b));
  return {found: true, x, y, w: r.width, h: r.height, hit_ok: hitOk,
          hit_tag: hitEl ? hitEl.tagName : null,
          hit_title: hitEl ? hitEl.getAttribute('title') : null};
})()"""

FIND_PAUSE_JS = r"""(() => {
  const svg = document.querySelector('svg.lucide-circle-pause');
  if (!svg) return {found: false};
  const b = svg.closest('button') || svg.parentElement;
  const r = b.getBoundingClientRect();
  return {found: true, x: r.x + r.width / 2, y: r.y + r.height / 2};
})()"""


MSG_CONTAINER_STATE_JS = r"""(() => {
  const el = document.querySelector('.messages-container');
  if (!el) return { found: false };
  const r = el.getBoundingClientRect();
  return { found: true, sh: el.scrollHeight, ch: el.clientHeight, st: el.scrollTop,
           x: r.x + r.width / 2, y: r.y + r.height / 2,
           gov: document.querySelectorAll('[data-gov-block="delegation-group"]').length };
})()"""

GOV_GROUP_COUNT_JS = "document.querySelectorAll('[data-gov-block=\"delegation-group\"]').length"


async def scroll_search_gov_group(page, max_wheels=30, dy=500):
    """真实滚轮向上搜索委派组锚点（消息流虚拟化/分页时）；有界尝试。

    目标容器 = `.messages-container`（消息流 ScrollBarContainer）；每轮上滚触发
    历史加载（scrollHeight 增长），命中 [data-gov-block="delegation-group"] 即停。
    """
    s = await ev(page, MSG_CONTAINER_STATE_JS)
    if not s.get("found"):
        return {"found": False, "reason": "no .messages-container", "state": s}
    await page.mouse.move(s["x"], s["y"])
    trail = []
    for i in range(max_wheels):
        if s.get("gov"):
            return {"found": True, "wheels": i, "state": s, "trail": trail}
        await page.mouse.wheel(0, -dy)
        await asyncio.sleep(0.6)
        s = await ev(page, MSG_CONTAINER_STATE_JS)
        trail.append({"wheel": i + 1, "st": s.get("st"), "sh": s.get("sh"), "gov": s.get("gov")})
    return {"found": bool(s.get("gov")), "wheels": max_wheels, "state": s, "trail": trail}


async def prepare(page, require_target_session=True):
    """通用前置：onboarding → #/agents → 会话 tab → 目标活动会话。"""
    st = {"steps": []}
    ob = await ev(page, "(() => ({ flag: localStorage.getItem('onboarding-completed'), hash: location.hash }))()")
    st["onboarding"] = ob
    if ob.get("flag") != "true":
        st["ok"] = False
        st["reason"] = "onboarding 屏障"
        return st
    if ob.get("hash") != "#/agents":
        await ev(page, "location.hash = '#/agents'")
        await wait_for(page, "document.querySelectorAll('textarea').length > 0", 60, "agents page")
    st["steps"].append({"ensure_sessions_tab": await ensure_sessions_tab(page)})
    if require_target_session:
        st["steps"].append({"ensure_active_session": await ensure_active_session(page)})
    st["ok"] = True
    return st


async def back_to_main_if_subview(page, timeout=20):
    """若在子视图（只读徽章在场）则真实点击子视图返回按钮回主视图。"""
    sub = await ev(page, SUBVIEW_STATE_JS)
    if sub.get("readonlyBadge", 0) <= 0:
        return {"in_subview": False}
    r = await click_rect_of(page, FIND_SUBVIEW_BACK_JS)
    try:
        await wait_for(page, SUBVIEW_STATE_JS + ".readonlyBadge === 0", timeout=timeout, desc="back to main")
        return {"in_subview": True, "click": r, "restored": True}
    except TimeoutError:
        return {"in_subview": True, "click": r, "restored": False}


async def click_selector(page, selector, timeout=10):
    """真实点击 selector（first）；返回 found/box/error。"""
    loc = page.locator(selector).first
    try:
        if await loc.count() == 0:
            return {"found": False, "selector": selector}
        box = await loc.bounding_box()
        await loc.click(timeout=timeout * 1000)
        return {"found": True, "selector": selector, "box": box}
    except Exception as e:
        return {"found": False, "selector": selector, "error": f"{type(e).__name__}: {e}"[:300]}


async def textarea_hit_count(page, sel=TA_SEL):
    """W6-G1g D-T5 self-check: count how many textarea nodes the selector matches.

    Returns an int:
      >0  selector usable
       0  selector matched nothing (stale copy / wrong page -> instrument defect)
      -1  the probe evaluation itself failed (instrument error, not "absent")
    Never collapse a failed probe into 0 ("confirmed absent").
    """
    try:
        n = await ev(page, f"document.querySelectorAll({json.dumps(sel)}).length")
        return int(n)
    except Exception:  # noqa: BLE001
        return -1


async def type_into_textarea(page, text, sel=TA_SEL, delay=15):
    """真实键入：先真实点击聚焦 textarea，再 keyboard.type；返回 value 回读。

    W6-G1g: runs a textarea hit-count self-check first so a stale selector surfaces
    as an instrument defect (hit_count=0) instead of a bare "textarea 未找到".
    """
    hits = await textarea_hit_count(page, sel)
    if hits <= 0:
        return {"found": False, "selector": sel, "hit_count": hits,
                "reason": "textarea_selector_no_hit" if hits == 0 else "textarea_probe_error"}
    loc = page.locator(sel).first
    try:
        await loc.click(timeout=10000)
    except Exception as as_e:  # noqa: BLE001
        return {"found": False, "selector": sel, "hit_count": hits,
                "reason": "textarea_click_failed",
                "error": f"{type(as_e).__name__}: {as_e}"[:300]}
    await page.keyboard.type(text, delay=delay)
    value = await ev(page, f"document.querySelector({json.dumps(sel)})?.value ?? null")
    return {"found": True, "selector": sel, "hit_count": hits,
            "value_len": len(value or ""), "value": (value or "")[:120]}


async def press_enter(page):
    await page.keyboard.press("Enter")


def load_result_template(entry: str):
    return {"entry": entry, "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
            "i7": {}, "steps": [], "verdict": None, "notes": []}


def finish(result: dict, name: str):
    path = dump_evidence(name, result)
    result["_evidence"] = path
    print(json.dumps({"verdict": result["verdict"], "notes": result["notes"]}, ensure_ascii=False))
    return result
