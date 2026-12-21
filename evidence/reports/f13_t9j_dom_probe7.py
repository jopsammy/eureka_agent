# -*- coding: utf-8 -*-
"""T9-J/J.1 DOM 双证终探针 v2：UI 真实操作序列（进 agent 工作区 → 开会话面板 → 激活父会话）。

证 A：活测父 session_1790592000160（DB children=3）→ 委派区 DOM 条目
证 B：零子 kernel-mirror 行（New session - 13:20:29）→ 委派区形态
证 C：左栏行集 vs DB 谓词行集对账
"""
import asyncio
import json
import sqlite3
import time

import requests
import websockets

CDP = "http://127.0.0.1:9333"
DB = r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db"
AGENT = "agent_1786455138768_4d2dad0c"
PARENT_A = "session_1790592000160_7v1746jts"
POLL = 20.0
OUT = r"test_reports\f13_t9j_dom_probe7.json"

result = {"probe": "f13_t9j_dom_probe7", "captured_at": time.strftime("%Y-%m-%dT%H:%M:%S")}


def db_facts():
    conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=10)
    cur = conn.cursor()
    children_a = cur.execute(
        "SELECT id,name,source FROM sessions WHERE parent_session_id=?", (PARENT_A,)
    ).fetchall()
    mirror_b = cur.execute(
        "SELECT id,name FROM sessions WHERE name LIKE '%13:20:29.152Z%' LIMIT 1"
    ).fetchall()
    top_names = cur.execute(
        "SELECT name FROM sessions WHERE parent_session_id IS NULL AND (source IS NULL OR source='user') "
        "ORDER BY created_at DESC LIMIT 12"
    ).fetchall()
    conn.close()
    return {
        "children_of_parent_a": [dict(zip(("id", "name", "source"), r)) for r in children_a],
        "mirror_b": [dict(zip(("id", "name"), r)) for r in mirror_b],
        "leftbar_top12_names": [r[0] for r in top_names],
    }


FIBER_STORE = """
(() => {
  const rootEl = document.getElementById('root')
  if (!rootEl) return null
  const key = Object.keys(rootEl).find((k) => k.startsWith('__reactContainer$'))
  if (!key) return null
  const seen = new Set(); const stack = [rootEl[key]]
  while (stack.length && seen.size < 40000) {
    const f = stack.pop(); if (!f || seen.has(f)) continue; seen.add(f)
    const v = f.memoizedProps && f.memoizedProps.value
    if (v && typeof v === 'object') {
      const s = typeof v.getState === 'function' ? v : (v.store && typeof v.store.getState === 'function' ? v.store : null)
      if (s) return s
    }
    if (f.child) stack.push(f.child)
    if (f.sibling) stack.push(f.sibling)
  }
  return null
})()
"""

JS_CLICK_AGENT = r"""
(() => {
  const cands = [...document.querySelectorAll('button, div, span, li, a')].filter(el => {
    const t = (el.textContent || '').trim();
    return t === '⭐️⭐️eureka';
  });
  if (!cands.length) return { clicked: false, reason: 'agent entry not found' };
  cands.sort((a, b) => a.querySelectorAll('*').length - b.querySelectorAll('*').length);
  cands[0].dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  return { clicked: true };
})()
"""

JS_CLICK_SESSIONS = r"""
(() => {
  const cands = [...document.querySelectorAll('button, div, span, [role=tab], [role=button]')].filter(el => {
    const t = (el.textContent || '').trim();
    return t === '会话';
  });
  if (!cands.length) return { clicked: false, reason: 'sessions tab not found' };
  cands.sort((a, b) => a.querySelectorAll('*').length - b.querySelectorAll('*').length);
  cands[0].dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  return { clicked: true };
})()
"""

JS_ACTIVATE = (
    "(() => { const store = " + FIBER_STORE + "; if (!store) return { ok: false, step: 'no-store' };"
    " const m = store.getState().runtime.chat.activeSessionIdMap;"
    " const before = m['%s'] || null;"
    " store.dispatch({type:'runtime/setActiveAgentId', payload:'%s'});"
    " store.dispatch({type:'runtime/setActiveSessionIdAction', payload:{agentId:'%s', sessionId:'%s'}});"
    " return { ok: store.getState().runtime.chat.activeSessionIdMap['%s'] === '%s', before }; })()"
)

JS_DELEG = r"""
(() => {
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
  let n, titleEl = null
  while ((n = w.nextNode())) { if ((n.textContent||'').includes('Delegated')) { titleEl = n.parentElement; break } }
  if (!titleEl) return { sectionFound: false }
  let sec = titleEl
  for (let i = 0; i < 3 && sec.parentElement; i++) sec = sec.parentElement
  const items = [...sec.querySelectorAll('[title]')].map(e => e.title)
  return { sectionFound: true, titleText: (titleEl.textContent||'').trim(), itemCount: items.length, items: items.slice(0,10) }
})()
"""

JS_LEFTBAR = r"""
(() => {
  // 左栏容器 = 含多个「New session -」或「未命名」行的最近滚动容器
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
  let n; const names = [];
  while ((n = w.nextNode())) {
    const t = (n.textContent||'').trim();
    if (/^New session - 2026/.test(t) || t === '未命名' || /^New session/.test(t)) names.push(n.parentElement);
  }
  if (!names.length) return { found: false };
  // 最低公共容器近似：第一个行节点的第4层祖先
  let ctn = names[0];
  for (let i = 0; i < 4 && ctn.parentElement; i++) ctn = ctn.parentElement;
  const rows = [];
  for (const it of ctn.querySelectorAll('*')) {
    if (it.children.length === 0) {
      const t = (it.textContent||'').trim();
      if (t.length > 2) rows.push(t.slice(0, 52));
    }
  }
  // 虚拟列表总高（估算总行数 = 高度/行高）
  let sc = ctn;
  while (sc && sc.parentElement) {
    const st = getComputedStyle(sc);
    if (st.overflowY === 'auto' || st.overflowY === 'scroll') break;
    sc = sc.parentElement;
  }
  const innerH = sc && sc.firstElementChild ? sc.firstElementChild.getBoundingClientRect().height : null;
  return { found: true, rows: [...new Set(rows)].slice(0, 32), rowCountDom: [...new Set(rows)].length,
           scrollH: sc ? sc.scrollHeight : null, innerH, estTotal: innerH && innerH > 100 ? Math.round(innerH / 49) : null };
})()
"""


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("page not found")


async def main():
    facts = db_facts()
    result["db_facts"] = facts
    mirror_b_id = facts["mirror_b"][0]["id"] if facts["mirror_b"] else None

    async with websockets.connect(get_page_ws(), max_size=50 * 1024 * 1024) as ws:
        mid = 0

        async def call(method, params=None, timeout=60):
            nonlocal mid
            mid += 1
            await ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
            while True:
                msg = json.loads(await asyncio.wait_for(ws.recv(), timeout))
                if msg.get("id") == mid:
                    if "error" in msg:
                        raise RuntimeError(str(msg["error"]))
                    return msg.get("result", {})

        async def ev(expr):
            res = await call("Runtime.evaluate", {"expression": expr, "awaitPromise": True, "returnByValue": True})
            if res.get("exceptionDetails"):
                raise RuntimeError(json.dumps(res.get("exceptionDetails"), ensure_ascii=False)[:500])
            return res.get("result", {}).get("value")

        await ev("(() => { location.hash = '#/agents'; return 1; })()")
        await asyncio.sleep(2)
        result["click_agent"] = await ev(JS_CLICK_AGENT)
        await asyncio.sleep(3)
        result["click_sessions"] = await ev(JS_CLICK_SESSIONS)
        await asyncio.sleep(4)

        # 证 C（先抓左栏基线——当前活跃会话未定，行集与活跃无关）
        result["leftbar_baseline"] = await ev(JS_LEFTBAR)

        # 证 A
        result["activate_A"] = await ev(JS_ACTIVATE % (AGENT, AGENT, AGENT, PARENT_A, AGENT, PARENT_A))
        t0 = time.time()
        domA = None
        while time.time() - t0 < POLL:
            domA = await ev(JS_DELEG)
            if domA and domA.get("sectionFound") and domA.get("itemCount", 0) > 0:
                break
            await asyncio.sleep(0.7)
        result["dom_A_deleg"] = domA
        result["dom_A_elapsed_s"] = round(time.time() - t0, 2)

        # 证 B
        if mirror_b_id:
            result["activate_B"] = await ev(JS_ACTIVATE % (AGENT, AGENT, AGENT, mirror_b_id, AGENT, mirror_b_id))
            await asyncio.sleep(4)
            result["dom_B_deleg"] = await ev(JS_DELEG)

        # 恢复
        before = (result.get("activate_A") or {}).get("before")
        if before and before not in (PARENT_A, mirror_b_id):
            await ev(JS_ACTIVATE % (AGENT, AGENT, AGENT, before, AGENT, before))
            result["restored_to"] = before

    lb = result.get("leftbar_baseline") or {}
    j = {
        "A_db_children": len(facts["children_of_parent_a"]),
        "A_activate_ok": bool((result.get("activate_A") or {}).get("ok")),
        "A_deleg_found": bool((result.get("dom_A_deleg") or {}).get("sectionFound")),
        "A_items": (result.get("dom_A_deleg") or {}).get("itemCount", 0),
        "A_item_titles": (result.get("dom_A_deleg") or {}).get("items", []),
        "B_deleg_found": bool((result.get("dom_B_deleg") or {}).get("sectionFound")),
        "C_leftbar_found": bool(lb.get("found")),
        "C_leftbar_rowcount_dom": lb.get("rowCountDom"),
        "C_est_total_rows": lb.get("estTotal"),
        "C_scrollH": lb.get("scrollH"),
    }
    top12 = facts["leftbar_top12_names"]
    mirror_names = [n for n in top12 if "New session -" in n]
    lb_rows = lb.get("rows") or []
    j["C_top12_mirror_names_in_dom"] = sum(1 for n in mirror_names if any(n[:26] in r for r in lb_rows))
    j["C_top12_total"] = len(top12)
    result["judgment"] = j

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(json.dumps(j, ensure_ascii=False, indent=1))
    print("leftbar rows[:14]:", json.dumps((lb.get("rows") or [])[:14], ensure_ascii=False))


asyncio.run(main())
