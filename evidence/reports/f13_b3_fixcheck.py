# -*- coding: utf-8 -*-
"""f13 D-3a 修复生效验证：dev 页面实际拿到的 AgentSessionMessages.tsx 是否含修复特征。"""
import asyncio
import json
import urllib.request

import websockets

CHECK = """
fetch('/src/renderer/src/pages/agents/components/AgentSessionMessages.tsx')
  .then(r => r.text())
  .then(t => JSON.stringify({has_fix: t.includes('didInitialSyncRef'), len: t.length}))
"""


async def main() -> None:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": CHECK, "awaitPromise": True, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 1:
                print(m["result"]["result"].get("value"))
                return


asyncio.run(main())
