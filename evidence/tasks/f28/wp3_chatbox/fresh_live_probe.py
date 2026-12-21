# -*- coding: utf-8 -*-
"""空 userData 实例：列表等待 → 打开会话 → 锚点/点击链。"""
import asyncio, json, pathlib, urllib.request
import websockets

OUT = pathlib.Path(r"D:\eureka_agent\test_reports\f28\wp3_chatbox")


async def main():
    d = json.load(urllib.request.urlopen("http://127.0.0.1:9358/json", timeout=5))
    t = [x for x in d if x.get("type") == "page" and "5198" in x.get("url", "")][0]
    ws = await websockets.connect(t["webSocketDebuggerUrl"], max_size=1 << 26)
    i = 0; pend = {}; ev = []
    async def rd():
        async for raw in ws:
            m = json.loads(raw)
            if "id" in m:
                f = pend.pop(m["id"], None)
                if f and not f.done(): f.set_result(m)
            else: ev.append(m)
    task = asyncio.ensure_future(rd())
    async def send(method, params=None, timeout=25):
        nonlocal i
        i += 1; f = asyncio.get_event_loop().create_future(); pend[i] = f
        await ws.send(json.dumps({"id": i, "method": method, "params": params or {}}))
        return (await asyncio.wait_for(f, timeout=timeout)).get("result", {})
    async def js(e, timeout=25):
        r = await send("Runtime.evaluate", {"expression": e, "awaitPromise": True, "returnByValue": True}, timeout)
        return r.get("result", {}).get("value")
    await send("Runtime.enable"); await send("Network.enable"); await send("Page.enable")
    res = {}
    await send("Page.reload", {}, timeout=10)
    await asyncio.sleep(12)
    st = await js("(() => { const el=document.querySelector('[data-madoka-switch]'); return el?el.getAttribute('data-madoka-state'):null; })()")
    if st != "eureka":
        await js("document.querySelector('[data-madoka-switch] [role=switch]').click(); true", 10)
        for _ in range(40):
            await asyncio.sleep(1)
            s = await js("(() => { const el=document.querySelector('[data-madoka-switch]'); return el?el.getAttribute('data-madoka-state')+'/'+el.getAttribute('data-madoka-phase'):null; })()")
            if s == "eureka/idle": break
    await js("location.hash='#/agents'; true", 10)
    n = 0
    for _ in range(12):
        await asyncio.sleep(2)
        n = await js("document.querySelectorAll('.draggable-content,[class*=session-item]').length")
        if n: break
    res["sessions"] = n
    res["modeTool"] = await js("document.querySelectorAll('[data-eureka-mode-tool]').length")
    res["unbound"] = await js("(document.body.innerText||'').includes('未绑定模型')")
    res["timeOrigin"] = await js("performance.timeOrigin")
    if n:
        res["clicked"] = await js("""(() => { const els=Array.from(document.querySelectorAll('.draggable-content,[class*=session-item]'));
          const hit=els.find(e=>((e.getAttribute('title')||'')+(e.textContent||'')).includes('f28-e2e-probe'))||els[0];
          if(!hit) return false; const inner=hit.querySelector('[class*=ant-dropdown-trigger]')||hit; inner.click(); return true; })()""")
        await asyncio.sleep(8)
        res["counts"] = await js("""(() => ({url:location.href,
          caps:document.querySelectorAll('[data-eureka-capability]').length,
          states:document.querySelectorAll('[data-eureka-topic-state]').length,
          msgs:document.querySelectorAll('[class*=message-item],[class*=MessageItem],[data-message-id]').length}))()""")
        if res["counts"]["caps"] == 0:
            await js("""(() => { const bs=Array.from(document.querySelectorAll('.ant-dropdown-trigger,button,[role=button]'));
              bs.filter(b=>/more|更多|ellipsis|dropdown|操作/i.test((b.getAttribute('aria-label')||'')+' '+(b.title||'')+' '+String(b.className||''))).slice(0,6).forEach(b=>b.click()); return true; })()""")
            await asyncio.sleep(2)
            res["counts_after_dropdown"] = await js("""(() => ({caps:document.querySelectorAll('[data-eureka-capability]').length,
              states:document.querySelectorAll('[data-eureka-topic-state]').length}))()""")
        if res["counts"]["caps"] > 0 or (res.get("counts_after_dropdown") or {}).get("caps", 0) > 0:
            ev.clear()
            await js("""(() => { const el=document.querySelector('[data-eureka-capability="revert"]'); if(el) el.click(); return !!el; })()""")
            await asyncio.sleep(2)
            res["revert"] = {"reqs": [e["params"]["request"]["url"] for e in ev if e.get("method")=="Network.requestWillBeSent" and "/api/session/" in e["params"]["request"]["url"]],
                             "resps": [e["params"]["response"]["status"] for e in ev if e.get("method")=="Network.responseReceived" and "/api/session/" in e["params"]["response"]["url"]]}
    OUT.joinpath("f28_fresh_live.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    task.cancel(); await asyncio.gather(task, return_exceptions=True); await ws.close()
    return res


r = asyncio.run(main())
print(json.dumps(r, ensure_ascii=False)[:1200])
