"""页面状态速查：当前路由 / 链面与面板 DOM 是否在。"""
import asyncio
import json
import urllib.request

import websockets

EXPR = """JSON.stringify({
  url: location.href,
  chain: !!document.querySelector('[data-blackbox="chain"]'),
  panel: !!document.querySelector('[data-blackbox="panel"]'),
  agentLinks: [...document.querySelectorAll('a')].map((a) => a.getAttribute('href')).filter((h) => h && h.includes('agent')).slice(0, 5)
})"""


async def main() -> None:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    for t in tabs:
        if t.get("type") == "page":
            print("PAGE:", t.get("url", "")[:100])
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": EXPR, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 1:
                print(m["result"]["result"].get("value"))
                break


asyncio.run(main())
