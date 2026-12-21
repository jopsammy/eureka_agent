"""f9 N7 修复验证：CDP 读黑盒快照 DEV 行 + 生命链 DOM（CDP 9333，只读）。"""
import asyncio
import json
import urllib.request

import websockets

EXPR = r"""
(async () => {
  const r = await window.api.blackbox.getSnapshot();
  const s = r.snapshot;
  const dev = (s.processBus || []).find((x) => x.member === 'DEV') || null;
  const chain = [...document.querySelectorAll('span[data-blackbox="chain"]')].map((c) =>
    [...c.children].filter((el) => el.style.width === '4px').map((el) => getComputedStyle(el).backgroundColor)
  );
  return JSON.stringify({ dev, chainDom: chain, url: location.href });
})()
"""


async def main() -> None:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    pages = [t for t in tabs if t.get("type") == "page" and t.get("url")]
    print("pages:", [(p["url"][:60]) for p in pages])
    page = [p for p in pages if "5173" in p["url"]][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
        await ws.send(
            json.dumps(
                {
                    "id": 1,
                    "method": "Runtime.evaluate",
                    "params": {"expression": EXPR, "awaitPromise": True, "returnByValue": True},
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
