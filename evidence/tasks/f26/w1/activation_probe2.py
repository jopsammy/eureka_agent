# -*- coding: utf-8 -*-
"""读取 persist:cherry-studio → 找 active agent 字段 → 写入/点击激活。"""
import asyncio, json, pathlib, urllib.request
import websockets

OUT = pathlib.Path(r"D:\eureka_agent\test_reports\f26\w1")
AGENT = "agent_1793645446071_1j2fz7lut"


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
    await send("Runtime.enable"); await send("Page.enable")
    res = {}
    info = await js("""(() => { const raw=localStorage.getItem('persist:cherry-studio'); if(!raw) return null;
      const root=JSON.parse(raw); const out={keys:Object.keys(root)};
      out.activeish={}; out.agentish={};
      for (const k of Object.keys(root)) {
        if (/active/i.test(k)) out.activeish[k]=String(root[k]).slice(0,200);
        if (/agent/i.test(k)) out.agentish[k]=String(root[k]).slice(0,400);
      }
      return out; })()""")
    res["persist"] = info
    # attempt 1: set activeAgentId if a persist key exists
    setres = await js("""(() => { const raw=localStorage.getItem('persist:cherry-studio'); if(!raw) return 'no';
      const root=JSON.parse(raw); let changed=[];
      const AG='agent_1793645446071_1j2fz7lut';
      for (const k of Object.keys(root)) {
        if (/active/i.test(k) && /agent/i.test(k)) {
          try { const v=JSON.parse(root[k]); if (v && typeof v==='object') { v.id=AG; v.activeAgentId=AG; root[k]=JSON.stringify(v); changed.push(k); } }
          catch(e){ root[k]=JSON.stringify(AG); changed.push(k); }
        }
      }
      if (changed.length) localStorage.setItem('persist:cherry-studio', JSON.stringify(root));
      return changed; })()""")
    res["persist_set"] = setres
    if setres:
        await send("Page.reload", {}, timeout=10)
        await asyncio.sleep(10)
    # fallback: click Eureka button
    clicked = await js("""(() => { const bs=Array.from(document.querySelectorAll('button,[role=button]'));
      const hit=bs.find(b=>((b.textContent||'').trim()==='Eureka')||((b.getAttribute('aria-label')||'').includes('Eureka')));
      if(!hit) return false; hit.click(); return true; })()""")
    res["clicked_eureka"] = clicked
    await asyncio.sleep(6)
    res["after"] = await js("""(() => ({url:location.href,
      agentRow:document.querySelectorAll('[data-agent-row]').length,
      sessions:document.querySelectorAll('.draggable-content,[class*=session-item]').length,
      modeTool:document.querySelectorAll('[data-eureka-mode-tool]').length,
      msg:(document.querySelectorAll('[class*=message-item],[class*=MessageItem],[data-message-id]').length),
      text:(document.body.innerText||'').slice(0,120)}))()""")
    OUT.joinpath("activation_probe2.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    task.cancel(); await asyncio.gather(task, return_exceptions=True); await ws.close()
    return res


r = asyncio.run(main())
print("persist_keys", (r.get("persist") or {}).get("keys"))
print("activeish", json.dumps((r.get("persist") or {}).get("activeish"), ensure_ascii=False)[:400])
print("set", r.get("persist_set"), "click", r.get("clicked_eureka"))
print("after", json.dumps(r.get("after"), ensure_ascii=False)[:400])
