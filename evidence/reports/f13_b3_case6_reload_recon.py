# -*- coding: utf-8 -*-
"""案6 reload 侦察：reload 前后 UI 视图状态 + 会话列表结构探测。"""
import asyncio
import json
import urllib.request

import websockets

VIEW = r"""
(() => {
  const ta = document.querySelector('textarea');
  const heads = [...document.querySelectorAll('h1,h2,h3,h4')].map(x => (x.textContent || '').trim().slice(0, 24)).filter(Boolean).slice(0, 8);
  // 侧栏/列表候选：可滚动容器中的重复结构条目
  const items = [...document.querySelectorAll('[class*="session" i], [class*="conversation" i], [class*="list" i] > *')]
    .filter(el => el.getBoundingClientRect().height > 20 && (el.textContent || '').trim().length > 0)
    .slice(0, 12).map(el => ({tag: el.tagName, cls: String(el.className).slice(0, 30), txt: (el.textContent || '').trim().slice(0, 26)}));
  const msgNodes = [...document.querySelectorAll('[class*="message" i]')].length;
  return JSON.stringify({hash: location.hash, ta: !!ta, heads, items, msgNodes,
                         bodyLen: (document.body.innerText || '').length});
})()"""


async def call(ws, id_, expr):
    await ws.send(json.dumps({"id": id_, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
    while True:
        m = json.loads(await ws.recv())
        if m.get("id") == id_:
            return m["result"]["result"]["value"]


async def main():
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json", timeout=5).read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=16 * 1024 * 1024) as ws:
        print("== before reload ==")
        print(json.dumps(json.loads(await call(ws, 1, VIEW)), ensure_ascii=False, indent=1)[:1200])
        print("\n== reload ==")
        await ws.send(json.dumps({"id": 2, "method": "Page.reload"}))
        await asyncio.sleep(8)
        print(json.dumps(json.loads(await call(ws, 3, VIEW)), ensure_ascii=False, indent=1)[:1200])
        await asyncio.sleep(5)
        print("\n== +13s ==")
        print(json.dumps(json.loads(await call(ws, 4, VIEW)), ensure_ascii=False, indent=1)[:1200])


if __name__ == "__main__":
    asyncio.run(main())
