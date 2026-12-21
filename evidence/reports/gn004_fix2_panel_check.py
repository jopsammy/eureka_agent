# -*- coding: utf-8 -*-
"""GN-004 审查·面板在场性核查（只读）。"""
import asyncio
import json
import urllib.request

import websockets

EXPR = """(() => {
  const p = document.querySelector('[data-blackbox="panel"]');
  const c = document.querySelector('[data-blackbox="chain"]');
  return JSON.stringify({ panel: !!p, chain: !!c, hash: location.hash });
})()"""


async def main() -> None:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    pages = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")]
    if not pages:
        print("NO_5173_PAGE:", [t.get("url") for t in tabs])
        return
    async with websockets.connect(pages[0]["webSocketDebuggerUrl"], max_size=50 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": EXPR, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 1:
                print(m["result"]["result"]["value"])
                return


asyncio.run(main())
