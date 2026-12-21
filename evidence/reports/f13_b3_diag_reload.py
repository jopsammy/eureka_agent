# -*- coding: utf-8 -*-
"""D-3a 归因诊断①：判定探针 v2 的 location.reload() 是否真的执行（timeOrigin/nav type）。"""
import asyncio
import datetime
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
                                      "params": {"expression": expr, "awaitPromise": True,
                                                 "returnByValue": True}}))
            while True:
                msg = json.loads(await ws.recv())
                if msg.get("id") == id_:
                    if "exceptionDetails" in msg["result"]:
                        return "EXC:" + json.dumps(msg["result"]["exceptionDetails"])[:200]
                    return msg["result"]["result"].get("value")

        nav = await call(1, "JSON.stringify(performance.getEntriesByType('navigation').map(e=>({type:e.type})))")
        t0 = await call(2, "performance.timeOrigin")
        href = await call(3, "location.href")
        print("href:", href)
        print("timeOrigin(ms):", t0, "=", datetime.datetime.fromtimestamp(t0 / 1000).strftime("%H:%M:%S.%f")[:-3])
        print("nav_type:", nav)
        print("R1_in_dom:", await call(4, "document.body.innerText.includes('F13D3AR1JYSX')"))
        print("R2_in_dom:", await call(5, "document.body.innerText.includes('F13D3AR2TAI3')"))
        print("gov_card:", await call(6, "document.body.innerText.includes('待裁决')"))
        print("api_ready:", await call(7, "!!(window.api && window.api.agentSessionStream)"))
        print("electron_ready:", await call(8, "!!(window.electron && window.electron.ipcRenderer)"))


asyncio.run(main())
