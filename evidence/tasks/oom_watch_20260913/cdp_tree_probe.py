# -*- coding: utf-8 -*-
"""OOM 排查：文件树节点规模探测（2026-09-13）

用途：验证「IDE 文件树是否随 fs 帧增长/重建」——风暴目录位于工作区深度 2，
在 listTree(root, 3) 枚举深度内；若树被帧驱动重建，antd Tree 节点数将随风暴线性增长，
与观测到的 DOM 节点/内存增长同源。

变更文档：.trae/documents/20260913_模块0_渲染进程OOM排查与插桩.md
用法：python cdp_tree_probe.py
"""
import asyncio
import json
import urllib.request

import websockets

CDP = "http://127.0.0.1:9222"

JS = """
(function () {
  var q = function (s) { try { return document.querySelectorAll(s).length; } catch (e) { return -1; } };
  return JSON.stringify({
    antTreeNodes: q('.ant-tree-treenode'),
    antTreeSwitchers: q('.ant-tree-switcher'),
    antTreeLists: q('.ant-tree-list'),
    idePanelEls: q('[data-testid^="ide-panel"]'),
    ideTreeRoot: q('[data-testid="ide-panel-tree-root"]'),
    totalNodes: document.getElementsByTagName('*').length,
    bodyChildren: document.body.children.length
  });
})()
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
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": JS, "returnByValue": True}}))
        while True:
            r = json.loads(await ws.recv())
            if r.get("id") == 1:
                v = ((r.get("result") or {}).get("result") or {}).get("value")
                try:
                    print(json.dumps(json.loads(v), ensure_ascii=False, indent=2))
                except Exception:
                    print(json.dumps(r, ensure_ascii=False, indent=2))
                return


if __name__ == "__main__":
    asyncio.run(main())
