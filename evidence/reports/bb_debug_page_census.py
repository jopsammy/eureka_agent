import asyncio
import json
import urllib.request

import websockets


async def main() -> None:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    for t in tabs:
        if t.get("type") == "page":
            print("TAB", t.get("url", "")[:60])
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    expr = r'JSON.stringify({path:location.hash||location.pathname, bbAll:document.querySelectorAll("[data-blackbox]").length, chain:!!document.querySelector("[data-blackbox=chain]"), nav:!!document.querySelector(".agent-navbar")})'
    async with websockets.connect(page["webSocketDebuggerUrl"]) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": expr, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 1:
                print(m["result"]["result"]["value"])
                break


asyncio.run(main())
