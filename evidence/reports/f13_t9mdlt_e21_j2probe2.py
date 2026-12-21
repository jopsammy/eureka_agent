# -*- coding: utf-8 -*-
"""f13 E21 J2 取证2：deep 节点祖先链 dump。"""
import asyncio
import json
import sys

import requests
import websockets

CDP = "http://127.0.0.1:9333"
P_DEEP = "d:/eureka_agent/test_reports/f7_stress_20260912/asar/trees/poison/normal/green_live_0.txt"

JS = r"""
(() => {
  const target = %s;
  const nodes = [...document.querySelectorAll('[data-testid="ide-panel"] [data-path="' + target + '"]')];
  const dump = (el) => {
    const chain = [];
    let cur = el;
    for (let i = 0; i < 14 && cur; i++) {
      chain.push({ tag: cur.tagName, cls: (cur.className && String(cur.className).slice(0, 90)) || (cur.getAttribute && cur.getAttribute('class')) || '', testid: cur.getAttribute ? cur.getAttribute('data-testid') : null });
      cur = cur.parentElement;
    }
    return chain;
  };
  return {
    matchCount: nodes.length,
    ancestors: nodes.map(dump),
    // 树内任意正常节点的对照（current-note.md —— 树点击后曾 selected=true）
    ctrl: (() => {
      const c = document.querySelector('[data-testid="ide-panel"] [data-path="d:/eureka_agent/current-note.md"]');
      return c ? dump(c) : null;
    })(),
    // antd 树行统计
    treeRows: document.querySelectorAll('[data-testid="ide-panel"] [role="treeitem"]').length,
    contentWrappers: document.querySelectorAll('[data-testid="ide-panel"] .ant-tree-node-content-wrapper').length,
  };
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

        d = await eval_js(JS % json.dumps(P_DEEP))
        print(json.dumps(d, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
