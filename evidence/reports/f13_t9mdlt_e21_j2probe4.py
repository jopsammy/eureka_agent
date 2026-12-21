# -*- coding: utf-8 -*-
"""f13 E21 取证4：antd treeData 嵌套里 normal.children 是否含 green_live_0.txt。"""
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
  while (stack.length && seen.size < 60000) {
    const f = stack.pop();
    if (!f || seen.has(f)) continue; seen.add(f);
    const p = f.memoizedProps;
    if (p && typeof p === 'object' && 'selectedKeys' in p && 'treeData' in p && Array.isArray(p.treeData)) {
      // 深搜 treeData 找 normal 节点
      const findDir = (nodes, name) => {
        for (const n of nodes) {
          if (String(n.key || '').endsWith('/' + name)) return n;
          if (n.children && n.children.length) { const r = findDir(n.children, name); if (r) return r; }
        }
        return null;
      };
      const findFile = (nodes, name) => {
        for (const n of nodes) {
          if (String(n.key || '').endsWith(name)) return { key: n.key };
          if (n.children && n.children.length) { const r = findFile(n.children, name); if (r) return r; }
        }
        return null;
      };
      const normal = findDir(p.treeData, 'normal');
      return {
        topLevelN: p.treeData.length,
        normalFound: !!normal,
        normalChildren: normal && normal.children ? normal.children.map(c => String(c.key)) : null,
        deepInData: !!findFile(p.treeData, 'green_live_0.txt'),
        poisonFound: !!findDir(p.treeData, 'poison'),
        treesDirChildren: (() => { const t = findDir(p.treeData, 'trees'); return t && t.children ? t.children.map(c => String(c.key)).slice(0, 8) : null; })(),
      };
    }
    if (f.child) stack.push(f.child);
    if (f.sibling) stack.push(f.sibling);
  }
  return { found: false };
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
