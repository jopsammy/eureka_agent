# -*- coding: utf-8 -*-
"""f13 E21 取证3：IdeFileTree fiber props（reveal.nonce/selectedFile）+ antd Tree expandedKeys 实值。"""
import asyncio
import json
import sys

import requests
import websockets

CDP = "http://127.0.0.1:9333"

JS = r"""
(() => {
  const rootEl = document.getElementById('root');
  const key = Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));
  const seen = new Set(); const stack = [rootEl[key]];
  const out = { ideFileTreeProps: null, antdTreeProps: null };
  while (stack.length && seen.size < 60000) {
    const f = stack.pop();
    if (!f || seen.has(f)) continue; seen.add(f);
    const p = f.memoizedProps;
    if (p && typeof p === 'object') {
      // IdeFileTree：props 含 roots + selectedFile + reveal
      if (!out.ideFileTreeProps && 'selectedFile' in p && 'reveal' in p && 'roots' in p) {
        out.ideFileTreeProps = {
          roots: p.roots,
          selectedFile: p.selectedFile,
          reveal: p.reveal ? { path: p.reveal.path, nonce: p.reveal.nonce } : null,
        };
      }
      // antd Tree：props 含 selectedKeys + treeData + expandedKeys
      if (!out.antdTreeProps && 'selectedKeys' in p && 'treeData' in p && p.expandedKeys !== undefined) {
        out.antdTreeProps = {
          selectedKeys: p.selectedKeys,
          expandedKeys: p.expandedKeys,
          controlledExpand: p.expandedKeys !== undefined,
        };
      }
    }
    if (out.ideFileTreeProps && out.antdTreeProps) break;
    if (f.child) stack.push(f.child);
    if (f.sibling) stack.push(f.sibling);
  }
  // expandedKeys 中 f7 链相关
  const ek = (out.antdTreeProps && out.antdTreeProps.expandedKeys) || [];
  out.f7_in_expanded = ek.filter(k => String(k).includes('f7_stress') || String(k).includes('test_reports'));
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
