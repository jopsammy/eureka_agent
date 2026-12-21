# -*- coding: utf-8 -*-
"""激活方案探针：localStorage 结构 + DOM agent 入口 + activeAgent 设置尝试。"""
import asyncio, json, pathlib, urllib.request
import websockets

OUT = pathlib.Path(r"D:\eureka_agent\test_reports\f26\w1")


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
    async def send(method, params=None, timeout=25):
        nonlocal i
        i += 1; f = asyncio.get_event_loop().create_future(); pend[i] = f
        await ws.send(json.dumps({"id": i, "method": method, "params": params or {}}))
        return (await asyncio.wait_for(f, timeout=timeout)).get("result", {})
    async def js(e, timeout=25):
        r = await send("Runtime.evaluate", {"expression": e, "awaitPromise": True, "returnByValue": True}, timeout)
        return r.get("result", {}).get("value")
    await send("Runtime.enable")
    res = {"to": await js("performance.timeOrigin")}
    res["ls_keys"] = await js("Object.keys(localStorage)")
    res["ls_agentish"] = await js("""(() => { const out={};
      for (const k of Object.keys(localStorage)) { if (/agent|persist/i.test(k)) { const v=localStorage.getItem(k)||''; out[k]=v.slice(0,300); } }
      return out; })()""")
    await js("location.hash='#/agents'; true")
    await asyncio.sleep(4)
    res["dom"] = await js("""(() => ({
      url: location.href,
      agentRow: document.querySelectorAll('[data-agent-row]').length,
      sessions: document.querySelectorAll('.draggable-content,[class*=session-item]').length,
      modeTool: document.querySelectorAll('[data-eureka-mode-tool]').length,
      eurekaText: (document.body.innerText||'').includes('eureka'),
      buttons: Array.from(document.querySelectorAll('button,[role=button]')).map(b=>((b.getAttribute('aria-label')||'')+'|'+(b.textContent||'').trim().slice(0,20))).filter(x=>/eureka|agent|会话|选择/i.test(x)).slice(0,20)
    }))()""")
    OUT.joinpath("activation_probe.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    task.cancel(); await asyncio.gather(task, return_exceptions=True); await ws.close()
    return res


r = asyncio.run(main())
print("keys", r.get("ls_keys"))
print("dom", json.dumps(r.get("dom"), ensure_ascii=False)[:600])
