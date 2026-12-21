# -*- coding: utf-8 -*-
"""f13 E19 B2 修正轮询：等「暂无委派空态消失 / 紧凑条目（0<n<=6）在场」。"""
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
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9mdlt_e19_b2.json")

result = {"probe": "e19_b2_retry", "captured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}


def db_facts():
    con = sqlite3.connect(f"file:{AG}?mode=ro", uri=True, timeout=10)
    cur = con.cursor()
    children = cur.execute(
        "SELECT id, name, source FROM sessions WHERE parent_session_id=?", (PARENT_A,)
    ).fetchall()
    con.close()
    return [dict(zip(("id", "name", "source"), r)) for r in children]


JS_ACTIVATE = (
    "(() => { const rootEl = document.getElementById('root');"
    " const key = Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));"
    " const seen = new Set(); const stack = [rootEl[key]];"
    " let store = null;"
    " while (stack.length && seen.size < 40000) { const f = stack.pop(); if (!f || seen.has(f)) continue; seen.add(f);"
    "  const v = f.memoizedProps && f.memoizedProps.value;"
    "  if (v && typeof v === 'object') { const s = typeof v.getState === 'function' ? v : (v.store && typeof v.store.getState === 'function' ? v.store : null); if (s) { store = s; break; } }"
    "  if (f.child) stack.push(f.child); if (f.sibling) stack.push(f.sibling); }"
    " if (!store) return { ok: false };"
    " store.dispatch({type:'runtime/setActiveAgentId', payload:'%s'});"
    " store.dispatch({type:'runtime/setActiveSessionIdAction', payload:{agentId:'%s', sessionId:'%s'}});"
    " return { ok: store.getState().runtime.chat.activeSessionIdMap['%s'] === '%s' }; })()"
)

JS_DELEG = r"""
(() => {
  const section = document.querySelector('[data-testid="delegated-section"]');
  const empty = document.querySelector('[data-testid="delegated-empty"]');
  const out = { delegatedSection: !!section, delegatedEmpty: !!empty,
                emptyText: empty ? empty.textContent.trim().slice(0, 20) : null };
  if (section) {
    // 紧凑条目 = delegated-section 内直接 [title]（排除嵌套圈大）
    const items = [...section.querySelectorAll('[title]')].map(e => e.title).filter(t => t && t.length > 1);
    out.sectionTitles = [...new Set(items)];
    // 条目文本（task · 前缀拼接形态）
    const leafTexts = [...section.querySelectorAll('*')].filter(e => e.children.length === 0 && (e.textContent||'').trim().length > 1)
      .map(e => (e.textContent||'').trim().slice(0, 40));
    out.leafTexts = [...new Set(leafTexts)].slice(0, 14);
  }
  return out;
})()
"""

JS_ACTIVE = (
    "(() => { const rootEl = document.getElementById('root');"
    " const key = Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));"
    " const seen = new Set(); const stack = [rootEl[key]];"
    " while (stack.length && seen.size < 40000) { const f = stack.pop(); if (!f || seen.has(f)) continue; seen.add(f);"
    "  const v = f.memoizedProps && f.memoizedProps.value;"
    "  if (v && typeof v === 'object') { const s = typeof v.getState === 'function' ? v : (v.store && typeof v.store.getState === 'function' ? v.store : null);"
    "   if (s) return { activeSession: s.getState().runtime.chat.activeSessionIdMap['%s'] || null }; }"
    "  if (f.child) stack.push(f.child); if (f.sibling) stack.push(f.sibling); } return null; })()"
)

JS_CLICK_BY_TEXT = r"""
(() => {
  // 点击委派区条目：section 内文本含目标名的可点击行
  const target = %s;
  const section = document.querySelector('[data-testid="delegated-section"]');
  if (!section) return { clicked: false, reason: 'no-section' };
  const cands = [...section.querySelectorAll('*')].filter(el =>
    (el.textContent || '').includes(target) && el.children.length <= 2);
  if (!cands.length) return { clicked: false, reason: 'no-cand' };
  cands.sort((a, b) => a.textContent.length - b.textContent.length);
  cands[0].dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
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
    children = db_facts()
    result["db_children"] = children
    db_names = [c["name"] for c in children]

    async with websockets.connect(get_page_ws(), max_size=80 * 1024 * 1024) as ws:
        mid = 0

        async def ev(expr, timeout=60):
            nonlocal mid
            mid += 1
            await ws.send(json.dumps({"id": mid, "method": "Runtime.evaluate",
                                      "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
            while True:
                msg = json.loads(await asyncio.wait_for(ws.recv(), timeout + 15))
                if msg.get("id") == mid:
                    r = msg.get("result", {})
                    if r.get("exceptionDetails"):
                        raise RuntimeError(json.dumps(r.get("exceptionDetails"), ensure_ascii=False)[:600])
                    return r.get("result", {}).get("value")

        # 激活（先切走再切回——重新触发 activeSessionId 边沿）
        await ev(JS_ACTIVATE % (AGENT, AGENT, PARENT_A, AGENT, PARENT_A))
        t0 = time.time()
        deleg = None
        while time.time() - t0 < 10:
            deleg = await ev(JS_DELEG)
            titles = deleg.get("sectionTitles") or []
            if deleg.get("delegatedEmpty") is False and len(titles) > 0:
                break
            # 也接受 leafTexts 命中 DB 子行名
            leafs = deleg.get("leafTexts") or []
            if any(any(n in (lf or "") for lf in leafs) for n in db_names):
                break
            await asyncio.sleep(0.8)
        result["B2_deleg_settled"] = deleg
        elapsed = round(time.time() - t0, 1)
        result["B2_elapsed_s"] = elapsed

        # 对账
        titles = (deleg or {}).get("sectionTitles") or []
        leafs = (deleg or {}).get("leafTexts") or []
        matched = [n for n in db_names if any(n in t for t in titles) or any(n in (l or "") for l in leafs)]
        result["B2_reconcile"] = {
            "db_names": db_names, "dom_titles": titles[:12], "dom_leafs": leafs,
            "matched": matched,
            "verdict": "PASS" if len(matched) == len(db_names) else ("PARTIAL" if matched else "FAIL"),
        }

        # 点击第一条目 → 子会话激活
        if matched:
            click = await ev(JS_CLICK_BY_TEXT % json.dumps(matched[0]))
            result["B2_click"] = click
            await asyncio.sleep(2.5)
            result["B2_after_click_active"] = await ev(JS_ACTIVE % AGENT)
            result["B2_click_verdict"] = "PASS" if (result["B2_after_click_active"] or {}).get("activeSession") not in (None, PARENT_A) else "FAIL"

    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"elapsed {elapsed}s | empty={deleg.get('delegatedEmpty') if deleg else None}")
    print("titles:", json.dumps(titles[:10], ensure_ascii=False))
    print("leafs:", json.dumps(leafs, ensure_ascii=False))
    print("reconcile:", json.dumps(result["B2_reconcile"]["matched"], ensure_ascii=False), result["B2_reconcile"]["verdict"])
    print("click:", json.dumps(result.get("B2_click"), ensure_ascii=False),
          "| after:", json.dumps(result.get("B2_after_click_active"), ensure_ascii=False),
          "|", result.get("B2_click_verdict"))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
