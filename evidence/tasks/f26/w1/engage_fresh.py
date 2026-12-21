# -*- coding: utf-8 -*-
"""确保 eureka ON（engage 链创建 agent），供后续 DB 绑定。"""
import asyncio, json, urllib.request
import websockets


async def main():
    d = json.load(urllib.request.urlopen("http://127.0.0.1:9358/json", timeout=5))
    t = [x for x in d if x.get("type") == "page" and "5198" in x.get("url", "")][0]
    ws = await websockets.connect(t["webSocketDebuggerUrl"], max_size=1 << 26)
    i = 0; pend = {}
    async def rd():
        async for raw in ws:
            m = json.loads(raw)
            if "id" in m:
                f = pend.pop(m["id"], None)
                if f and not f.done(): f.set_result(m)
    task = asyncio.ensure_future(rd())
    async def js(e):
        nonlocal i
        i += 1; f = asyncio.get_event_loop().create_future(); pend[i] = f
        await ws.send(json.dumps({"id": i, "method": "Runtime.evaluate", "params": {"expression": e, "awaitPromise": True, "returnByValue": True}}))
        r = await asyncio.wait_for(f, timeout=20)
        return r.get("result", {}).get("result", {}).get("value")
    await js("1")
    st = await js("(() => { const el=document.querySelector('[data-madoka-switch]'); return el?el.getAttribute('data-madoka-state'):null; })()")
    print("state_before", st)
    if st != "eureka":
        await js("document.querySelector('[data-madoka-switch] [role=switch]').click(); true")
        for _ in range(80):
            await asyncio.sleep(1)
            s = await js("(() => { const el=document.querySelector('[data-madoka-switch]'); return el?el.getAttribute('data-madoka-state')+'/'+el.getAttribute('data-madoka-phase'):null; })()")
            if s == "eureka/idle":
                print("engaged", s); break
        else:
            print("engage not idle", s)
    print("url", await js("location.href"))
    task.cancel(); await asyncio.gather(task, return_exceptions=True); await ws.close()

asyncio.run(main())
