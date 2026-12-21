# -*- coding: utf-8 -*-
"""页面结构快照：href + body 前 1500 字符 + 候选点击元素。"""
import asyncio
import json
import sys
import urllib.request

import websockets

sys.stdout.reconfigure(encoding="utf-8")

tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]


async def main():
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=32 * 1024 * 1024) as ws:
        async def call(id_, expr):
            await ws.send(json.dumps({"id": id_, "method": "Runtime.evaluate",
                                      "params": {"expression": expr, "returnByValue": True}}))
            while True:
                m = json.loads(await ws.recv())
                if m.get("id") == id_:
                    return m["result"]["result"].get("value")

        print("href:", await call(1, "location.href"))
        body = await call(2, "document.body.innerText || ''")
        print("=== body head ===")
        print(body[:1200])
        print("=== eureka candidates ===")
        cands = await call(3, """(() => {
          const out = [];
          for (const e of document.querySelectorAll('div,span,a,li,p')) {
            const t = (e.innerText || '').trim();
            if (t && t.length <= 20 && /eureka/i.test(t)) {
              out.push({tag: e.tagName, text: t, n_child: e.children.length});
            }
          }
          return JSON.stringify(out.slice(0, 10));
        })()""")
        print(cands)


asyncio.run(main())
