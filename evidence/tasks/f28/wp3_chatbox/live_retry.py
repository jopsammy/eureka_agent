# -*- coding: utf-8 -*-
import asyncio, json, pathlib, urllib.request
import websockets

OUT = pathlib.Path(r"D:\eureka_agent\test_reports\f28\wp3_chatbox")


async def main():
    d = json.load(urllib.request.urlopen("http://127.0.0.1:9358/json", timeout=5))
    t = [x for x in d if x.get("type") == "page" and "5198" in x.get("url", "")][0]
    ws = await websockets.connect(t["webSocketDebuggerUrl"], max_size=1 << 26)
    i = 0; pend = {}
    async def rd():
        async for raw in ws:
            mm = json.loads(raw)
            if "id" in mm:
                f = pend.pop(mm["id"], None)
                if f and not f.done(): f.set_result(mm)
    task = asyncio.ensure_future(rd())
    async def js(e):
        nonlocal i
        i += 1; f = asyncio.get_event_loop().create_future(); pend[i] = f
        await ws.send(json.dumps({"id": i, "method": "Runtime.evaluate", "params": {"expression": e, "awaitPromise": True, "returnByValue": True}}))
        r = await asyncio.wait_for(f, timeout=20)
        return r.get("result", {}).get("result", {}).get("value")
    await js("1")
    out = {}
    n = 0
    for _ in range(15):
        await asyncio.sleep(2)
        n = await js("document.querySelectorAll('.draggable-content,[class*=session-item]').length")
        if n: break
    out["sessions"] = n
    out["modeTool"] = await js("document.querySelectorAll('[data-eureka-mode-tool]').length")
    if n:
        out["clicked"] = await js("""(() => { const els=Array.from(document.querySelectorAll('.draggable-content,[class*=session-item]'));
          const hit=els.find(e=>((e.getAttribute('title')||'')+(e.textContent||'')).includes('f28-e2e-probe'))||els[0];
          if(!hit) return false; const inner=hit.querySelector('[class*=ant-dropdown-trigger]')||hit; inner.click(); return true; })()""")
        await asyncio.sleep(8)
        out["counts"] = await js("""(() => ({url:location.href,
          caps:document.querySelectorAll('[data-eureka-capability]').length,
          states:document.querySelectorAll('[data-eureka-topic-state]').length,
          msgs:document.querySelectorAll('[class*=message-item],[class*=MessageItem],[data-message-id]').length,
          unbound:(document.body.innerText||'').includes('未绑定模型')}))()""")
    OUT.joinpath("live_retry.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    task.cancel(); await asyncio.gather(task, return_exceptions=True); await ws.close()
    return out


r = asyncio.run(main())
print(json.dumps(r, ensure_ascii=False))
