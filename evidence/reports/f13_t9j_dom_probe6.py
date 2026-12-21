# -*- coding: utf-8 -*-
"""T9-J/J.1 DOM 诊断探针6：激活后页面形态 + 左栏容器真实结构（器械缺口定位）。"""
import asyncio
import json

import requests
import websockets

CDP = "http://127.0.0.1:9333"
AGENT = "agent_1786455138768_4d2dad0c"
PARENT_A = "session_1790592000160_7v1746jts"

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

JS_ACTIVATE = (
    "(() => { const store = " + FIBER_STORE + "; if (!store) return { ok: false, step: 'no-store' };"
    " store.dispatch({type:'runtime/setActiveAgentId', payload:'%s'});"
    " store.dispatch({type:'runtime/setActiveSessionIdAction', payload:{agentId:'%s', sessionId:'%s'}});"
    " return { ok: true }; })()" % (AGENT, AGENT, PARENT_A)
)

JS_DIAG = r"""
(() => {
  const txt = document.body.textContent;
  const out = {};
  out.bodyLen = txt.length;
  out.hasNewSessionTitle = txt.includes('New session - 2026-09-28');
  out.hasAgentName = txt.includes('eureka');
  out.hasDelegated = txt.includes('Delegated');
  out.errorSnippets = [];
  const m = txt.match(/获取会话失败|agent_not_found|错误[:：][^\s]{0,40}/g);
  if (m) out.errorSnippets = m.slice(0, 5);
  // 左栏候选：找含多行会话名的最近公共容器——用「New session - 2026-09-28T13:2」全部实例
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n; const nodes = [];
  while ((n = w.nextNode())) {
    const t = (n.textContent || '').trim();
    if (/^New session - 2026-09-28T/.test(t)) nodes.push(n.parentElement);
  }
  out.newSessionTextCount = nodes.length;
  if (nodes.length >= 1) {
    // 取第一个的祖先链
    const chain = [];
    let cur = nodes[0];
    for (let i = 0; i < 6 && cur; i++) {
      chain.push({ tag: cur.tagName, cls: (cur.className || '').toString().slice(0, 60), childCount: cur.children.length });
      cur = cur.parentElement;
    }
    out.firstNodeChain = chain;
  }
  // AddButton 文案探测：找疑似新建按钮
  const btns = [...document.querySelectorAll('button, [role=button], .ant-btn')].map(b => (b.textContent || '').trim()).filter(t => t && t.length < 16);
  out.buttonTexts = [...new Set(btns)].slice(0, 25);
  return out;
})()
"""


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("page not found")


async def main():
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
        r0 = await ev(JS_DIAG)
        print("[before activate]", json.dumps(r0, ensure_ascii=False, indent=1)[:2200])
        r1 = await ev(JS_ACTIVATE)
        print("[activate]", json.dumps(r1, ensure_ascii=False))
        await asyncio.sleep(6)
        r2 = await ev(JS_DIAG)
        print("[after activate]", json.dumps(r2, ensure_ascii=False, indent=1)[:2600])
        with open(r"test_reports\f13_t9j_dom_probe6.json", "w", encoding="utf-8") as f:
            json.dump({"before": r0, "activate": r1, "after": r2}, f, ensure_ascii=False, indent=1)


asyncio.run(main())
