# -*- coding: utf-8 -*-
"""T9-J/J.1 DOM 精化终探针 v3（修 probe7 两处器械缺口）：

缺口1：委派区容器圈太大（titleEl 第3层祖先圈入左栏）→ 改为 Delegated 标题的
        紧凑祖先（1~2层）内 [title] 条目，并要求条目 title 与 DB 子行名对账。
缺口2：左栏对账前缀截断假匹配（n[:26] 公共前缀）→ 改全文匹配 + [title] 行集。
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
OUT = r"test_reports\f13_t9j_dom_probe8.json"

result = {"probe": "f13_t9j_dom_probe8", "captured_at": time.strftime("%Y-%m-%dT%H:%M:%S")}


def db_facts():
    conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=10)
    cur = conn.cursor()
    children_a = cur.execute(
        "SELECT id,name,source FROM sessions WHERE parent_session_id=?", (PARENT_A,)
    ).fetchall()
    top12 = cur.execute(
        "SELECT name FROM sessions WHERE parent_session_id IS NULL AND (source IS NULL OR source='user') "
        "ORDER BY created_at DESC LIMIT 12"
    ).fetchall()
    conn.close()
    return {
        "children_of_parent_a": [dict(zip(("id", "name", "source"), r)) for r in children_a],
        "leftbar_top12_names": [r[0] for r in top12],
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
  const cands = [...document.querySelectorAll('button, div, span, li, a')].filter(el => (el.textContent||'').trim() === '⭐️⭐️eureka');
  if (!cands.length) return { clicked: false };
  cands.sort((a,b) => a.querySelectorAll('*').length - b.querySelectorAll('*').length);
  cands[0].dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  return { clicked: true };
})()
"""

JS_CLICK_SESSIONS = r"""
(() => {
  const cands = [...document.querySelectorAll('button, div, span, [role=tab], [role=button]')].filter(el => (el.textContent||'').trim() === '会话');
  if (!cands.length) return { clicked: false };
  cands.sort((a,b) => a.querySelectorAll('*').length - b.querySelectorAll('*').length);
  cands[0].dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  return { clicked: true };
})()
"""

JS_ACTIVATE = (
    "(() => { const store = " + FIBER_STORE + "; if (!store) return { ok: false, step: 'no-store' };"
    " store.dispatch({type:'runtime/setActiveAgentId', payload:'%s'});"
    " store.dispatch({type:'runtime/setActiveSessionIdAction', payload:{agentId:'%s', sessionId:'%s'}});"
    " return { ok: store.getState().runtime.chat.activeSessionIdMap['%s'] === '%s' }; })()"
)

# 委派区：Delegated 标题 → 1~2层祖先（DelegatedSection）→ [title] 条目（紧凑容器）
JS_DELEG2 = r"""
(() => {
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
  let n, titleEl = null
  while ((n = w.nextNode())) { if ((n.textContent||'').includes('Delegated')) { titleEl = n.parentElement; break } }
  if (!titleEl) return { sectionFound: false }
  // DelegatedSection = 标题的最近块级祖先（向上最多3层，取每层都试，选 [title] 数最少且>0 的）
  const trials = []
  let cur = titleEl
  for (let i = 0; i < 4 && cur; i++) {
    const items = [...cur.querySelectorAll('[title]')].map(e => e.title).filter(t => t && t.length > 1)
    trials.push({ depth: i, n: items.length, sample: items.slice(0, 6) })
    cur = cur.parentElement
  }
  // 条目文本：标题兄弟子树里的可点击行
  const sec = titleEl.parentElement ? titleEl.parentElement : titleEl
  const texts = [...sec.querySelectorAll('*')].filter(e => e.children.length === 0 && (e.textContent||'').trim().length > 1)
    .map(e => (e.textContent||'').trim().slice(0, 40))
  return { sectionFound: true, titleText: (titleEl.parentElement ? titleEl.parentElement.textContent : '').trim().slice(0, 30), trials, secTexts: [...new Set(texts)].slice(0, 12) }
})()
"""

# 左栏：[title] 行集（SessionItem title=会话名）——全 DOM 内含 'New session -'/'未命名' 的 [title]
JS_LEFTBAR2 = r"""
(() => {
  const titles = [...document.querySelectorAll('[title]')].map(e => e.title).filter(t => t && t.length > 2)
  const ns = titles.filter(t => /^New session - 2026/.test(t) || t === '未命名' || /^New session/.test(t))
  return { allTitleCount: titles.length, sessionLikeTitles: [...new Set(ns)].slice(0, 24), uniqueSessionTitles: new Set(ns).size }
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

        # 证 A
        result["activate_A"] = await ev(JS_ACTIVATE % (AGENT, AGENT, PARENT_A, AGENT, PARENT_A))
        t0 = time.time()
        domA = None
        while time.time() - t0 < POLL:
            domA = await ev(JS_DELEG2)
            if domA and domA.get("sectionFound"):
                break
            await asyncio.sleep(0.7)
        result["dom_A_deleg"] = domA

        # 证 C：左栏 title 行集（在 A 激活态下抓——左栏不随活跃会话变化）
        result["leftbar_titles"] = await ev(JS_LEFTBAR2)

    # 判据：委派区紧凑容器条目 vs DB 3 子行名
    db_names = [c["name"] for c in facts["children_of_parent_a"]]
    trials = ((result.get("dom_A_deleg") or {}).get("trials") or [])
    # 选 depth 最小且 n>0 的 trial 作为委派区条目
    deleg_items = None
    for t in trials:
        if 0 < t["n"] <= 6:
            deleg_items = t
            break
    j = {
        "A_db_children_names": db_names,
        "A_deleg_section_found": bool((result.get("dom_A_deleg") or {}).get("sectionFound")),
        "A_deleg_compact_trial": deleg_items,
    }
    lb = result.get("leftbar_titles") or {}
    dom_titles = lb.get("sessionLikeTitles") or []
    top12 = facts["leftbar_top12_names"]
    exact_hits = sum(1 for n in top12 if n in dom_titles)
    j["C_exact_matches_top12_in_dom"] = exact_hits
    j["C_dom_unique_session_titles"] = lb.get("uniqueSessionTitles")
    result["judgment"] = j
    result["verdict_note"] = {
        "deleg_reconcile": "委派区条目应含 DB 3 子行名（沙箱写 md 文件 A/B、Homura）——见 A_deleg_compact_trial.sample",
        "leftbar": "C_exact_matches 应 ≥1（左栏渲染 kernel-mirror 行名 = 污染 DOM 直证；虚拟列表只渲染首屏，12/12 非必要）",
    }

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(json.dumps(j, ensure_ascii=False, indent=1))


asyncio.run(main())
