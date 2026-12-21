# -*- coding: utf-8 -*-
"""f13 E21 取证5：IdeFileTree/antd Tree/ide-panel-tree 容器实例计数（双渲染面判定）。"""
import asyncio
import json
import sys

import requests
import websockets

CDP = "http://127.0.0.1:9333"

JS = r"""
(() => {
  // DOM 面
  const domCounts = {
    idePanel: document.querySelectorAll('[data-testid="ide-panel"]').length,
    idePanelTree: document.querySelectorAll('[data-testid="ide-panel-tree"]').length,
    antTree: document.querySelectorAll('.ant-tree').length,
    antTreeInPanel: document.querySelectorAll('[data-testid="ide-panel"] .ant-tree').length,
    treeRoot: document.querySelectorAll('[data-testid="ide-panel-tree-root"]').length,
    idePanelToggle: document.querySelectorAll('[data-testid="ide-panel-toggle"]').length,
  };
  // fiber 面：数 IdeFileTree 形态组件（props 含 selectedFile+reveal+roots）与 antd Tree 形态
  const rootEl = document.getElementById('root');
  const key = Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));
  const seen = new Set(); const stack = [rootEl[key]];
  const ideFileTrees = [];
  const antdTrees = [];
  while (stack.length && seen.size < 80000) {
    const f = stack.pop();
    if (!f || seen.has(f)) continue; seen.add(f);
    const p = f.memoizedProps;
    if (p && typeof p === 'object') {
      if ('selectedFile' in p && 'reveal' in p && 'roots' in p && Array.isArray(p.roots)) {
        ideFileTrees.push({ roots: p.roots, revealNonce: p.reveal ? p.reveal.nonce : null,
          selectedFile: p.selectedFile, memoized: true,
          el: f.stateNode instanceof Element ? !!f.stateNode : 'fiber-no-dom' });
      }
      if ('selectedKeys' in p && 'treeData' in p && Array.isArray(p.treeData) && p.expandedKeys !== undefined) {
        antdTrees.push({ topLevelN: p.treeData.length,
          firstRootChildrenN: p.treeData[0] && p.treeData[0].children ? p.treeData[0].children.length : null,
          selectedKeys: p.selectedKeys, expandedN: p.expandedKeys.length });
      }
    }
    if (f.child) stack.push(f.child);
    if (f.sibling) stack.push(f.sibling);
  }
  return { domCounts, ideFileTreeN: ideFileTrees.length, ideFileTrees: ideFileTrees.slice(0, 4),
           antdTreeN: antdTrees.length, antdTrees: antdTrees.slice(0, 4) };
})()
"""


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("渲染页未找到")


async def main():
    async with websockets.connect(get_page_ws(), max_size=80 * 1024 * 1024) as ws:
        mid = 0

        async def ev(expr):
            nonlocal mid
            mid += 1
            await ws.send(json.dumps({"id": mid, "method": "Runtime.evaluate",
                                      "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
            while True:
                msg = json.loads(await asyncio.wait_for(ws.recv(), 90))
                if msg.get("id") == mid:
                    return msg.get("result", {}).get("result", {}).get("value")

        d = await ev(JS)
        print(json.dumps(d, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
