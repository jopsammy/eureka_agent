# -*- coding: utf-8 -*-
"""OOM 排查：UI 位置探测（2026-09-13）

用途：报告渲染层当前所在路由/可见文本/可点击元素，用于定位「如何到达 agents 页面
（IDE 面板 Dock 所在处）」——面板挂载是 E2 复现实验的前提。

变更文档：.trae/documents/20260913_模块0_渲染进程OOM排查与插桩.md
用法：python cdp_where.py
"""
import asyncio
import json
import urllib.request

import websockets

CDP = "http://127.0.0.1:9222"

JS = """
(function () {
  var btns = Array.from(document.querySelectorAll('button,[role="button"],[role="tab"],a[href]'))
    .map(function (e) {
      return {
        tag: e.tagName,
        text: (e.innerText || e.getAttribute('aria-label') || e.getAttribute('title') || '').trim().slice(0, 30),
        testid: e.getAttribute('data-testid') || '',
        href: e.getAttribute('href') || ''
      };
    })
    .filter(function (x) { return x.text || x.testid; })
    .slice(0, 50);
  return JSON.stringify({
    href: location.href,
    hash: location.hash,
    title: document.title,
    nodes: document.getElementsByTagName('*').length,
    textSample: (document.body.innerText || '').replace(/\\s+/g, ' ').slice(0, 400),
    clickables: btns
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
                    print(v)
                return


if __name__ == "__main__":
    asyncio.run(main())
