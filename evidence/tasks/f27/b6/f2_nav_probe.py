import asyncio
import json
import sys
import urllib.request

import websockets

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
TARGET = "session_1792593260396_i8u4ytwnr"


async def main():
    pages = json.load(urllib.request.urlopen("http://127.0.0.1:9333/json/list"))
    page = [x for x in pages if x.get("type") == "page" and x.get("url", "").startswith("http://127.0.0.1:5173")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=2**24) as ws:
        seq = 0

        async def cmd(method, params=None):
            nonlocal seq
            seq += 1
            await ws.send(json.dumps({"id": seq, "method": method, "params": params or {}}))
            while True:
                message = json.loads(await ws.recv())
                if message.get("id") == seq:
                    return message

        expr = f"""(()=>{{const n=document.querySelector('[data-cluster-node="{TARGET}"]');if(!n)return 'no-node';n.click();return 'clicked';}})()"""
        print(await cmd("Runtime.evaluate", {"expression": expr, "returnByValue": True}))
        await asyncio.sleep(1.2)
        probe = """JSON.stringify({nav:document.querySelector('[data-testid="agent-messages-scroll"]')?.getAttribute('data-nav-current'),mode:document.querySelector('[data-testid="agent-messages-scroll"]')?.getAttribute('data-nav-mode'),path:document.querySelector('[data-testid="agent-messages-scroll"]')?.getAttribute('data-nav-path'),panel:!!document.querySelector('[data-cluster-tree-panel]'),body:document.body.innerText.slice(0,500)})"""
        result = await cmd("Runtime.evaluate", {"expression": probe, "returnByValue": True})
        print(result.get("result", {}).get("result", {}).get("value"))


asyncio.run(main())
