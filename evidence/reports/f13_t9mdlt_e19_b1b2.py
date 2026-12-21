# -*- coding: utf-8 -*-
"""f13 统一 MDLT 批 · E19 通道B B1（左栏零 subagent）+ B2（委派区可点 + 对账）。

判据（j1_recon §四 + 变更档 §三章-8）：
  B1: 左栏谓词行集（新：mirror IS NOT 1）∩ DOM [title] = 应在场；镜像行（旧谓词独有）∩ DOM = 应 ∅。窗口 10s。
  B2: 激活活测父（session_1790592000160_7v1746jts，DB 3 子行）→ Delegated 区条目与 listChildSessions 对账 + 点击条目 → 子会话激活。
标定：10s = T9C 实测核镜像登记 0.3~0.5s + GES 秒级 ≈1s ×10（j1_recon §四同式）。
"""
import asyncio
import json
import sqlite3
import sys
import time
from pathlib import Path

import requests
import websockets

CDP = "http://127.0.0.1:9333"
AG = r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db"
AGENT = "agent_1786455138768_4d2dad0c"
PARENT_A = "session_1790592000160_7v1746jts"
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9mdlt_e19_b1b2.json")

result = {"probe": "e19_b1b2", "captured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}


def db_facts():
    con = sqlite3.connect(f"file:{AG}?mode=ro", uri=True, timeout=10)
    cur = con.cursor()
    children = cur.execute(
        "SELECT id, name, source FROM sessions WHERE parent_session_id=?", (PARENT_A,)
    ).fetchall()
    # 新谓词（E19 修复后默认口径）：parent IS NULL AND source IN (NULL,'user') AND mirror IS NOT 1
    new_pred = cur.execute(
        "SELECT name FROM sessions WHERE parent_session_id IS NULL AND (source IS NULL OR source='user') "
        "AND json_extract(configuration,'$.mirror') IS NOT 1 ORDER BY created_at DESC LIMIT 15"
    ).fetchall()
    # 旧谓词独有（镜像行——修复后应被排除）
    mirror_only = cur.execute(
        "SELECT name FROM sessions WHERE parent_session_id IS NULL AND (source IS NULL OR source='user') "
        "AND json_extract(configuration,'$.mirror') IS 1 ORDER BY created_at DESC LIMIT 15"
    ).fetchall()
    con.close()
    return {
        "children_of_parent_a": [dict(zip(("id", "name", "source"), r)) for r in children],
        "new_pred_top15": [r[0] for r in new_pred],
        "mirror_only_top15": [r[0] for r in mirror_only],
    }


JS_CLICK_AGENT = r"""
(() => {
  const cands = [...document.querySelectorAll('button, div, span, li, a')].filter(el => (el.textContent||'').trim() === '⭐️⭐️eureka');
  if (!cands.length) return { clicked: false };
  cands.sort((a,b) => a.querySelectorAll('*').length - b.querySelectorAll('*').length);
  cands[0].dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  return { clicked: true };
})()
"""

JS_ACTIVATE = (
    "(() => { const rootEl = document.getElementById('root');"
    " const key = Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));"
    " const seen = new Set(); const stack = [rootEl[key]];"
    " let store = null;"
    " while (stack.length && seen.size < 40000) { const f = stack.pop(); if (!f || seen.has(f)) continue; seen.add(f);"
    "  const v = f.memoizedProps && f.memoizedProps.value;"
    "  if (v && typeof v === 'object') { const s = typeof v.getState === 'function' ? v : (v.store && typeof v.store.getState === 'function' ? v.store : null); if (s) { store = s; break; } }"
    "  if (f.child) stack.push(f.child); if (f.sibling) stack.push(f.sibling); }"
    " if (!store) return { ok: false, step: 'no-store' };"
    " store.dispatch({type:'runtime/setActiveAgentId', payload:'%s'});"
    " store.dispatch({type:'runtime/setActiveSessionIdAction', payload:{agentId:'%s', sessionId:'%s'}});"
    " return { ok: store.getState().runtime.chat.activeSessionIdMap['%s'] === '%s' }; })()"
)

JS_LEFTBAR = r"""
(() => {
  const titles = [...document.querySelectorAll('[title]')].map(e => e.title).filter(t => t && t.length > 2);
  return { allTitleCount: titles.length, uniqueTitles: [...new Set(titles)] };
})()
"""

# probe8 JS_DELEG2 同款（紧凑容器）+ E19 新增 delegated-section/delegated-empty testid 检查
JS_DELEG = r"""
(() => {
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
  let n, titleEl = null
  while ((n = w.nextNode())) { if ((n.textContent||'').includes('Delegated')) { titleEl = n.parentElement; break } }
  const section = document.querySelector('[data-testid="delegated-section"]');
  const empty = document.querySelector('[data-testid="delegated-empty"]');
  const out = {
    sectionFound: !!titleEl,
    delegatedSectionTestid: !!section,
    delegatedEmpty: !!empty,
    emptyText: empty ? empty.textContent.trim().slice(0, 30) : null,
  };
  if (titleEl) {
    const trials = []
    let cur = titleEl
    for (let i = 0; i < 4 && cur; i++) {
      const items = [...cur.querySelectorAll('[title]')].map(e => e.title).filter(t => t && t.length > 1)
      trials.push({ depth: i, n: items.length, sample: items.slice(0, 8) })
      cur = cur.parentElement
    }
    out.trials = trials
  }
  return out
})()
"""

JS_ACTIVE_SESSION = (
    "(() => { const rootEl = document.getElementById('root');"
    " const key = Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));"
    " const seen = new Set(); const stack = [rootEl[key]];"
    " while (stack.length && seen.size < 40000) { const f = stack.pop(); if (!f || seen.has(f)) continue; seen.add(f);"
    "  const v = f.memoizedProps && f.memoizedProps.value;"
    "  if (v && typeof v === 'object') { const s = typeof v.getState === 'function' ? v : (v.store && v.store.getState === 'function' ? v.store : null);"
    "   if (s) return { activeSession: s.getState().runtime.chat.activeSessionIdMap['%s'] || null }; }"
    "  if (f.child) stack.push(f.child); if (f.sibling) stack.push(f.sibling); } return null; })()"
)

JS_CLICK_DELEG_ITEM = r"""
(() => {
  // 点击委派区条目（title = 目标子行名）
  const target = %s;
  const items = [...document.querySelectorAll('[title]')].filter(e => e.title === target);
  if (!items.length) return { clicked: false, target };
  items[0].dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  return { clicked: true, target };
})()
"""


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("渲染页未找到")


async def main():
    facts = db_facts()
    result["db_facts"] = facts

    async with websockets.connect(get_page_ws(), max_size=80 * 1024 * 1024) as ws:
        mid = 0

        async def ev(expr, timeout=60):
            nonlocal mid
            mid += 1
            await ws.send(json.dumps({"id": mid, "method": "Runtime.evaluate",
                                      "params": {"expression": expr, "awaitPromise": True, "returnByValue": True,
                                                 "timeout": timeout * 1000}}, ))
            while True:
                msg = json.loads(await asyncio.wait_for(ws.recv(), timeout + 15))
                if msg.get("id") == mid:
                    if "error" in msg:
                        raise RuntimeError(str(msg["error"]))
                    r = msg.get("result", {})
                    if r.get("exceptionDetails"):
                        raise RuntimeError(json.dumps(r.get("exceptionDetails"), ensure_ascii=False)[:800])
                    return r.get("result", {}).get("value")

        # 导航确保工作台在场
        await ev("location.hash = '#/agents'")
        await asyncio.sleep(2)
        await ev(JS_CLICK_AGENT)
        await asyncio.sleep(3)

        # ---- B1：左栏对账 ----
        lb = await ev(JS_LEFTBAR)
        dom_titles = set(lb.get("uniqueTitles") or [])
        mirror_top = facts["mirror_only_top15"]
        new_top = facts["new_pred_top15"]
        b1 = {
            "dom_title_count": len(dom_titles),
            "mirror_top15": mirror_top,
            "mirror_in_dom": [n for n in mirror_top if n in dom_titles],
            "new_pred_top15": new_top,
            "new_pred_in_dom": [n for n in new_top if n in dom_titles],
        }
        b1["b1_verdict"] = "PASS" if len(b1["mirror_in_dom"]) == 0 and len(b1["new_pred_in_dom"]) >= 1 else "FAIL"
        result["B1"] = b1

        # ---- B2：委派区 ----
        act = await ev(JS_ACTIVATE % (AGENT, AGENT, PARENT_A, AGENT, PARENT_A))
        result["B2_activate"] = act
        # 窗口 10s 轮询（j1_recon 标定）
        t0 = time.time()
        deleg = None
        while time.time() - t0 < 10:
            deleg = await ev(JS_DELEG)
            trials = deleg.get("trials") or []
            if any(t.get("n", 0) > 0 for t in trials):
                break
            await asyncio.sleep(0.7)
        result["B2_deleg"] = deleg

        # 对账：DB 子行名 vs 委派区条目
        db_names = [c["name"] for c in facts["children_of_parent_a"]]
        trials = (deleg or {}).get("trials") or []
        compact = None
        for t in trials:
            if 0 < t.get("n", 0) <= 6:
                compact = t
                break
        result["B2_reconcile"] = {
            "db_children": db_names,
            "compact_trial": compact,
        }
        if compact:
            dom_items = compact.get("sample") or []
            result["B2_reconcile"]["matched"] = [n for n in db_names if any(n in (d or "") or (d or "").endswith(n) for d in dom_items)]
            result["B2_reconcile"]["verdict"] = "PASS" if len(result["B2_reconcile"]["matched"]) >= 2 else "PARTIAL"

            # 点击第一条目 → 子会话激活
            child_target = facts["children_of_parent_a"][0]
            click = await ev(JS_CLICK_DELEG_ITEM % json.dumps(child_target["name"]))
            result["B2_click"] = click
            await asyncio.sleep(2.5)
            result["B2_after_click_active"] = await ev(JS_ACTIVE_SESSION % AGENT)
            result["B2_click_verdict"] = "PASS" if (result["B2_after_click_active"] or {}).get("activeSession") not in (None, PARENT_A) else "FAIL"

    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print("B1:", json.dumps({k: b1[k] for k in ("b1_verdict", "dom_title_count")}, ensure_ascii=False))
    print("  mirror_in_dom:", json.dumps(b1["mirror_in_dom"], ensure_ascii=False))
    print("  new_pred_in_dom:", json.dumps(b1["new_pred_in_dom"][:5], ensure_ascii=False))
    print("B2 activate:", json.dumps(result.get("B2_activate"), ensure_ascii=False))
    print("B2 compact:", json.dumps(compact, ensure_ascii=False) if compact else "None")
    print("B2 reconcile:", json.dumps(result.get("B2_reconcile", {}).get("verdict"), ensure_ascii=False),
          "| click:", json.dumps(result.get("B2_click"), ensure_ascii=False),
          "| after:", json.dumps(result.get("B2_after_click_active"), ensure_ascii=False),
          "|", result.get("B2_click_verdict"))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
