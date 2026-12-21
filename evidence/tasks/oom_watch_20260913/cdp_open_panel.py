# -*- coding: utf-8 -*-
"""OOM 排查：自动打开 IDE 面板（2026-09-13）

用途：通过 CDP 驱动 UI 到 agents（智能体）页面并展开 IDE 面板 Dock——
面板挂载是 E2 复现实验的前提（帧路径仅面板挂载后存在）。

步骤：① 点「智能体」导航 → ② 点 [data-testid="ide-panel-toggle"] → ③ 确认面板挂载。

变更文档：.trae/documents/20260913_模块0_渲染进程OOM排查与插桩.md
用法：python cdp_open_panel.py
"""
import asyncio
import json
import urllib.request

import websockets

CDP = "http://127.0.0.1:9222"

GO_AGENTS_JS = """
(function () {
  var cands = Array.from(document.querySelectorAll('div,a,button,li,span'))
    .filter(function (e) { return (e.innerText || '').trim() === '智能体' && e.children.length === 0; });
  if (!cands.length) return JSON.stringify({ok: false, reason: 'agent-nav-not-found'});
  cands[cands.length - 1].click();
  return JSON.stringify({ok: true, reason: 'clicked-agent-nav', count: cands.length});
})()
"""

TOGGLE_JS = """
(function () {
  var mounted = !!document.querySelector('[data-testid="ide-panel-tree-root"]');
  var nodes = document.getElementsByTagName('*').length;
  var b = document.querySelector('[data-testid="ide-panel-toggle"]');
  if (!b) return JSON.stringify({ok: false, reason: 'toggle-not-found', mounted: mounted, nodes: nodes});
  if (mounted) return JSON.stringify({ok: true, reason: 'already-open', nodes: nodes});
  b.click();
  return JSON.stringify({ok: true, reason: 'clicked-toggle', nodesBefore: nodes});
})()
"""

CHECK_JS = """
JSON.stringify({
  mounted: !!document.querySelector('[data-testid="ide-panel-tree-root"]'),
  nodes: document.getElementsByTagName('*').length,
  idePanelEls: document.querySelectorAll('[data-testid^="ide-panel"]').length
})
"""


def pick_page():
    raw = urllib.request.urlopen(CDP + "/json/list", timeout=5).read()
    for t in json.loads(raw):
        if t.get("type") == "page" and t.get("title") == "Cherry Studio":
            return t["webSocketDebuggerUrl"]
    return None


async def main():
    ws_url = pick_page()
    if not ws_url:
        print("no page target")
        return
    async with websockets.connect(ws_url, max_size=None) as ws:
        counter = 0

        async def call(method, params=None):
            nonlocal counter
            counter += 1
            mid = counter
            await ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
            while True:
                r = json.loads(await ws.recv())
                if r.get("id") == mid:
                    return r

        async def eval_js(expr):
            r = await call("Runtime.evaluate", {"expression": expr, "returnByValue": True})
            return ((r.get("result") or {}).get("result") or {}).get("value")

        v = await eval_js(GO_AGENTS_JS)
        print("nav:", v)
        await asyncio.sleep(4)

        v = await eval_js(TOGGLE_JS)
        print("toggle:", v)

        for i in range(8):
            await asyncio.sleep(2)
            c = await eval_js(CHECK_JS)
            print(f"  check {i}: {c}")
            try:
                if json.loads(c).get("mounted"):
                    print("[open-panel] IDE 面板已挂载 ✅")
                    return
            except Exception:
                pass
        print("[open-panel] 未确认挂载")


if __name__ == "__main__":
    asyncio.run(main())
