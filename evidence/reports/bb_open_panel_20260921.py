"""导航 agents + 等链面挂载 + 开面板（不发消息，留人类体验）。"""
import asyncio
import json
import urllib.request

import websockets

NAV = """(() => { if (!location.hash.includes('agents')) { location.hash = '#/agents'; return 'NAVIGATED'; } return 'ALREADY'; })()"""
WAIT_CHAIN = "(() => !!document.querySelector('[data-blackbox=\"chain\"]'))()"
CLICK = """(() => {
  const chain = document.querySelector('[data-blackbox="chain"]');
  if (!chain) return 'NO_CHAIN';
  if (document.querySelector('[data-blackbox="panel"]')) return 'ALREADY_OPEN';
  chain.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  return 'CLICKED';
})()"""
PANEL_OK = """(() => JSON.stringify({ panel: !!document.querySelector('[data-blackbox=\"panel\"]'), url: location.href }))()"""


async def call(ws, id_, expr):
    await ws.send(json.dumps({"id": id_, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
    while True:
        m = json.loads(await ws.recv())
        if m.get("id") == id_:
            return m["result"]["result"]["value"]


async def main() -> None:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
        print("nav:", await call(ws, 1, NAV))
        for _ in range(20):
            if await call(ws, 2, WAIT_CHAIN) == "true":
                break
            await asyncio.sleep(1.5)
        print("click:", await call(ws, 3, CLICK))
        await asyncio.sleep(2)
        print("panel:", await call(ws, 4, PANEL_OK))


asyncio.run(main())
