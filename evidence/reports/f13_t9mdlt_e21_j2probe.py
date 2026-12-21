# -*- coding: utf-8 -*-
"""f13 统一 MDLT 批 · E21 J2 疑点取证：selectedKeys prop 链 dump。"""
import asyncio
import json
import sys

import requests
import websockets

CDP = "http://127.0.0.1:9333"
P_DEEP = "d:/eureka_agent/test_reports/f7_stress_20260912/asar/trees/poison/normal/green_live_0.txt"

JS_DUMP = r"""
(() => {
  const target = %s;
  const out = {};
  // 1) deep 节点 wrapper classList 全量 + aria
  const node = document.querySelector('[data-testid="ide-panel"] [data-path="' + target + '"]');
  out.nodePresent = !!node;
  if (node) {
    const w = node.closest('.ant-tree-node-content-wrapper');
    out.wrapperClasses = w ? [...w.classList] : null;
    const treenode = node.closest('[role="treeitem"]');
    out.ariaSelected = treenode ? treenode.getAttribute('aria-selected') : null;
    out.treenodeClasses = treenode ? [...treenode.classList] : null;
  }
  // 2) fiber 爬：antd Tree（props 含 selectedKeys）
  const rootEl = document.getElementById('root');
  const key = Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));
  const seen = new Set(); const stack = [rootEl[key]];
  let treeProps = null;
  while (stack.length && seen.size < 60000) {
    const f = stack.pop();
    if (!f || seen.has(f)) continue; seen.add(f);
    const p = f.memoizedProps;
    if (p && typeof p === 'object' && 'selectedKeys' in p && 'treeData' in p) {
      treeProps = {
        selectedKeys: p.selectedKeys,
        expandedKeysCount: Array.isArray(p.expandedKeys) ? p.expandedKeys.length : (p.expandedKeys ? typeof p.expandedKeys : null),
        treeDataCount: Array.isArray(p.treeData) ? p.treeData.length : null,
      };
      break;
    }
    if (f.child) stack.push(f.child);
    if (f.sibling) stack.push(f.sibling);
  }
  out.antdTreeProps = treeProps;
  return out;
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

        async def eval_js(expr):
            nonlocal mid
            mid += 1
            await ws.send(json.dumps({"id": mid, "method": "Runtime.evaluate",
                                      "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
            while True:
                msg = json.loads(await asyncio.wait_for(ws.recv(), 90))
                if msg.get("id") == mid:
                    return msg.get("result", {}).get("result", {}).get("value")

        d = await eval_js(JS_DUMP % json.dumps(P_DEEP))
        print(json.dumps(d, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
