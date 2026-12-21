# -*- coding: utf-8 -*-
import asyncio, json, pathlib, urllib.request
import websockets

OUT = pathlib.Path(r"D:\eureka_agent\test_reports\f28\wp3_chatbox")


def tgt():
    d = json.load(urllib.request.urlopen("http://127.0.0.1:9358/json", timeout=5))
    return [t for t in d if t.get("type") == "page" and "5198" in t.get("url", "")][0]


async def main():
    t = tgt(); ws = await websockets.connect(t["webSocketDebuggerUrl"], max_size=1 << 26)
    i = 0; pend = {}; res = {}
    async def rd():
        async for raw in ws:
            m = json.loads(raw)
            if "id" in m:
                f = pend.pop(m["id"], None)
                if f and not f.done(): f.set_result(m)
    task = asyncio.ensure_future(rd())
    async def send(method, params=None):
        nonlocal i
        i += 1; f = asyncio.get_event_loop().create_future(); pend[i] = f
        await ws.send(json.dumps({"id": i, "method": method, "params": params or {}}))
        m = await asyncio.wait_for(f, timeout=20)
        return m.get("result", {})
    async def js(e):
        r = await send("Runtime.evaluate", {"expression": e, "awaitPromise": True, "returnByValue": True})
        return r.get("result", {}).get("value")
    await send("Runtime.enable")
    # ensure eureka on
    st = await js("(() => { const el=document.querySelector('[data-madoka-switch]'); return el?el.getAttribute('data-madoka-state'):null; })()")
    if st != "eureka":
        await js("document.querySelector('[data-madoka-switch] [role=switch]').click(); true")
        await asyncio.sleep(12)
    await js("location.hash='#/agents'; true")
    await asyncio.sleep(4)
    res["state"] = await js("(() => { const el=document.querySelector('[data-madoka-switch]'); return el?el.getAttribute('data-madoka-state'):null; })()")
    res["modeTool"] = await js("document.querySelectorAll('[data-eureka-mode-tool]').length")
    res["before"] = await js("(() => ({caps:document.querySelectorAll('[data-eureka-capability]').length, states:document.querySelectorAll('[data-eureka-topic-state]').length}))()")
    res["open"] = await js("""(() => { const els=Array.from(document.querySelectorAll('.draggable-content,[class*=session-item]'));
      const hit=els.find(e=>(e.textContent||'').trim().length>0); if(!hit) return false; hit.click(); return true; })()""")
    await asyncio.sleep(8)
    res["after"] = await js("""(() => ({caps:document.querySelectorAll('[data-eureka-capability]').length,
      kinds:Array.from(document.querySelectorAll('[data-eureka-capability]')).map(e=>e.getAttribute('data-eureka-capability')),
      states:document.querySelectorAll('[data-eureka-topic-state]').length, url:location.href}))()""")
    task.cancel(); await asyncio.gather(task, return_exceptions=True); await ws.close()
    return res


r = asyncio.run(main())
(OUT / "f28_cdp_anchors.json").write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(r, ensure_ascii=False))
