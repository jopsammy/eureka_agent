"""f9 实机取证：读取生命链 DOM 实测渲染色 + ChainModel 视图（CDP 9333）。

只读，零副作用。回答：主进程链帧 WCH=ACTIVE 时，渲染层 DOM 到底画的是什么色。
"""
import asyncio
import json
import urllib.request

import websockets

EXPR = r"""
(() => {
  const chains = [...document.querySelectorAll('span[data-blackbox="chain"]')];
  return JSON.stringify(chains.map((c, ci) => ({
    instance: ci,
    childCount: c.children.length,
    nodes: [...c.children].map((el) => ({
      w: el.style.width,
      h: el.style.height,
      bg: el.style.background,
      computed: getComputedStyle(el).backgroundColor
    }))
  })));
})()
"""


async def main() -> None:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
        await ws.send(
            json.dumps(
                {
                    "id": 1,
                    "method": "Runtime.evaluate",
                    "params": {"expression": EXPR, "returnByValue": True},
                }
            )
        )
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == 1:
                res = msg["result"]
                if "exceptionDetails" in res:
                    print("EXC", json.dumps(res["exceptionDetails"])[:800])
                    break
                print(json.dumps(json.loads(res["result"]["value"]), ensure_ascii=False, indent=1))
                break


asyncio.run(main())
