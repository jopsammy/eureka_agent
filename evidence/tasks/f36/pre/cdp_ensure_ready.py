import asyncio
import json
import urllib.request

import websockets


async def main():
    info = json.load(urllib.request.urlopen("http://127.0.0.1:9373/json/list"))
    page = [x for x in info if x.get("url", "").startswith("http://127.0.0.1:5213")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=2**24, open_timeout=10) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.enable"}))
        print(await asyncio.wait_for(ws.recv(), 10))
        expr = (
            "(async()=>{try{return await window.api.kernel.ensureReady()}"
            "catch(e){return {error:String(e&&e.stack||e)}}})()"
        )
        await ws.send(json.dumps({
            "id": 2,
            "method": "Runtime.evaluate",
            "params": {"expression": expr, "awaitPromise": True, "returnByValue": True, "timeout": 30000},
        }))
        while True:
            m = json.loads(await asyncio.wait_for(ws.recv(), 40))
            if m.get("id") == 2:
                print(json.dumps(m, ensure_ascii=False)[:3000])
                break


asyncio.run(main())
