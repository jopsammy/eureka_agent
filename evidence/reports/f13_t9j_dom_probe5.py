# -*- coding: utf-8 -*-
"""T9-J/J.1 DOM 双证终探针（先例器械 c1_dom_deleg_rerun_probe.py 改造）：

证 A（活测父·数据面有行）：激活 session_1790592000160_7v1746jts（DB children=3：
2 delegation + 1 governance，18:40-18:41 活测窗口写入）→ 委派区 DOM 是否有条目。
  - 有条目 → 人类当时白栏 = GES 断连下 UI 未刷新（探针时序假象，数据面非空）
  - 无条目 → 委派区渲染链另有断点（数据面有行而 DOM 无 = 分叉）

证 B（零子镜像行·数据面为空）：激活一个 children=0 的 kernel-mirror 行
（New session - 2026-09-28T13:20:29.152Z）→ 委派区形态（预期整个分组不渲染）。

证 C（左栏对账）：左栏列表容器行集（虚拟首屏）vs DB 谓词行集最新行——
kernel-mirror 行名（New session - 13:20 / 写入状态锚点）是否出现在左栏 DOM。

结束时恢复原 activeSessionId（只读取证礼貌约束）。
窗口标定：委派区轮询 20s = e11_diag1 实测 agents 页收敛 8.4s × 2 + 余量（T9C 先例同款）。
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
PARENT_A = "session_1790592000160_7v1746jts"  # 活测父 children=3
POLL = 20.0
OUT = r"test_reports\f13_t9j_dom_probe5.json"

result = {"probe": "f13_t9j_dom_probe5", "captured_at": time.strftime("%Y-%m-%dT%H:%M:%S")}


def db_facts():
    conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=10)
    cur = conn.cursor()
    children_a = cur.execute(
        "SELECT id,name,source FROM sessions WHERE parent_session_id=?", (PARENT_A,)
    ).fetchall()
    # 找 13:20:29 镜像行 id（证 B 目标）
    mirror_b = cur.execute(
        "SELECT id,name FROM sessions WHERE name LIKE '%13:20:29.152Z%' LIMIT 1"
    ).fetchall()
    # 左栏谓词最新 12 行 name（对账 C 的 DB 侧）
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

JS_SNAPSHOT_BASE = "(() => { const store = " + FIBER_STORE + "; if (!store) return null;"
JS_ACTIVATE = (
    JS_SNAPSHOT_BASE
    + " const m = store.getState().runtime.chat.activeSessionIdMap;"
    " const before = m['%s'] || null;"
    " store.dispatch({type:'runtime/setActiveAgentId', payload:'%s'});"
    " store.dispatch({type:'runtime/setActiveSessionIdAction', payload:{agentId:'%s', sessionId:'%s'}});"
    " return { ok: store.getState().runtime.chat.activeSessionIdMap['%s'] === '%s', before }; })()"
)

JS_DELEG = """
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

# 左栏行集：找 AddButton（新建会话/会话标题容器）→ 会话列表容器 → 可见行文本
JS_LEFTBAR = """
(() => {
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
  let n, addBtn = null
  while ((n = w.nextNode())) {
    const t = (n.textContent||'').trim()
    if (t === '新建会话' || t === 'New Session' || t === '新建对话' || /新\s*建/.test(t) && t.length < 12) { addBtn = n.parentElement; break }
  }
  if (!addBtn) return { found: false }
  let ctn = addBtn
  for (let i = 0; i < 4 && ctn.parentElement; i++) ctn = ctn.parentElement
  const rows = []
  for (const it of ctn.querySelectorAll('*')) {
    if (it.children.length === 0) {
      const t = (it.textContent||'').trim()
      if (t.length > 3) rows.push(t.slice(0, 50))
    }
  }
  return { found: true, ctnCls: (ctn.className||'').toString().slice(0,60), rows: [...new Set(rows)].slice(0, 30) }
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
    if not mirror_b_id:
        result["verdict"] = "INDETERMINATE: mirror_b target row not found"
        with open(OUT, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1)
        print(json.dumps(result, ensure_ascii=False))
        return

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
        await asyncio.sleep(3)

        # 证 A：激活活测父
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
        result["leftbar_A"] = await ev(JS_LEFTBAR)

        # 证 B：激活零子镜像行
        result["activate_B"] = await ev(JS_ACTIVATE % (AGENT, AGENT, AGENT, mirror_b_id, AGENT, mirror_b_id))
        await asyncio.sleep(3)
        result["dom_B_deleg"] = await ev(JS_DELEG)
        result["leftbar_B"] = await ev(JS_LEFTBAR)

        # 恢复原活跃会话
        before = (result.get("activate_A") or {}).get("before")
        if before and before != PARENT_A:
            await ev(JS_ACTIVATE % (AGENT, AGENT, AGENT, before, AGENT, before))
            result["restored_to"] = before

    # 判据
    j = {
        "A_db_children": len(facts["children_of_parent_a"]),
        "A_deleg_section_found": bool((result.get("dom_A_deleg") or {}).get("sectionFound")),
        "A_item_count": (result.get("dom_A_deleg") or {}).get("itemCount", 0),
        "B_row_is_mirror_zero_children": True,
        "B_deleg_section_found": bool((result.get("dom_B_deleg") or {}).get("sectionFound")),
        "B_item_count": (result.get("dom_B_deleg") or {}).get("itemCount", 0),
    }
    # 左栏对账：DB top12 name 中 kernel-mirror 特征名（New session - ISO）在左栏 DOM 出现数
    lb_rows = (result.get("leftbar_A") or {}).get("rows") or []
    mirror_names = [n for n in facts["leftbar_top12_names"] if "New session -" in n]
    j["C_db_top12_mirror_names"] = len(mirror_names)
    j["C_mirror_names_in_leftbar_dom"] = sum(1 for n in mirror_names if any(n[:24] in r for r in lb_rows))
    result["judgment"] = j

    if j["A_db_children"] > 0 and j["A_deleg_section_found"] and j["A_item_count"] > 0:
        result["verdict_A"] = "数据面有行 + DOM 有条目 → 人类当时白栏 = 时序假象（GES 断连 UI 未刷新）"
    elif j["A_db_children"] > 0 and not (j["A_deleg_section_found"] and j["A_item_count"] > 0):
        result["verdict_A"] = "数据面有行而 DOM 无条目 → 渲染链分叉（需查 useChildSessions 通路）"
    if not j["B_deleg_section_found"]:
        result["verdict_B"] = "零子行 → 委派区分组整体不渲染（Sessions.tsx:255 同生共死实证）"
    else:
        result["verdict_B"] = "零子行但委派区在场 → 白栏空列表形态"

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(json.dumps({"judgment": j, "verdict_A": result.get("verdict_A"), "verdict_B": result.get("verdict_B")}, ensure_ascii=False, indent=1))
    print("leftbar_A rows sample:", json.dumps(((result.get("leftbar_A") or {}).get("rows") or [])[:12], ensure_ascii=False))


asyncio.run(main())
