# -*- coding: utf-8 -*-
"""深链路由验证 + 会话面板根因取证（只读）。"""
import asyncio, json, pathlib, urllib.request
import websockets

OUT = pathlib.Path(r"D:\eureka_agent\test_reports\f28\wp3_chatbox")
SID = "ses_e62fc047effeaDTs1zD2pDEPFR"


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
    res = {"timeOrigin": await js("performance.timeOrigin")}
    # deep link attempt
    await js(f"location.hash='#/agents/{SID}'; true")
    await asyncio.sleep(4)
    res["deep_link"] = await js("""(() => ({
      url: location.href,
      bodyTextLen: (document.body.innerText||'').length,
      sessions: document.querySelectorAll('.draggable-content,[class*=session-item]').length,
      messages: document.querySelectorAll('[class*=message-item],[class*=MessageItem],[data-message-id]').length,
      caps: document.querySelectorAll('[data-eureka-capability]').length,
      modeTool: document.querySelectorAll('[data-eureka-mode-tool]').length,
      agentRow: document.querySelectorAll('[data-agent-row]').length,
      blankMain: !document.querySelector('#app-sidebar') ? null : !document.querySelector('[class*=AgentSidePanel],[class*=Sessions]')
    }))()""")
    # plain /agents for contrast
    await js("location.hash='#/agents'; true")
    await asyncio.sleep(6)
    res["plain_agents"] = await js("""(() => ({
      url: location.href,
      sessions: document.querySelectorAll('.draggable-content,[class*=session-item]').length,
      agentRow: document.querySelectorAll('[data-agent-row]').length,
      modeTool: document.querySelectorAll('[data-eureka-mode-tool]').length,
      bodyText: (document.body.innerText||'').slice(0,160)
    }))()""")
    OUT.joinpath("deep_link_probe.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    task.cancel(); await asyncio.gather(task, return_exceptions=True); await ws.close()
    return res


r = asyncio.run(main())
print(json.dumps(r, ensure_ascii=False)[:1000])
