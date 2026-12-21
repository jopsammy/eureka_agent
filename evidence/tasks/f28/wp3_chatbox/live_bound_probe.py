# -*- coding: utf-8 -*-
"""f28 C4/C5 + f26 WP3 可见面 live（模型已绑定）。"""
import asyncio, json, pathlib, time, urllib.request
import websockets

OUT = pathlib.Path(r"D:\eureka_agent\test_reports\f28\wp3_chatbox")
OUT.mkdir(parents=True, exist_ok=True)
T0 = time.monotonic()


def tgt():
    d = json.load(urllib.request.urlopen("http://127.0.0.1:9358/json", timeout=5))
    return [t for t in d if t.get("type") == "page" and "5198" in t.get("url", "")][0]


async def main():
    ws = await websockets.connect(tgt()["webSocketDebuggerUrl"], max_size=1 << 26)
    i = 0; pend = {}; ev = []
    async def rd():
        async for raw in ws:
            m = json.loads(raw)
            if "id" in m:
                f = pend.pop(m["id"], None)
                if f and not f.done(): f.set_result(m)
            else: ev.append(m)
    task = asyncio.ensure_future(rd())
    async def send(method, params=None):
        nonlocal i
        i += 1; f = asyncio.get_event_loop().create_future(); pend[i] = f
        await ws.send(json.dumps({"id": i, "method": method, "params": params or {}}))
        return (await asyncio.wait_for(f, timeout=20)).get("result", {})
    async def js(e):
        r = await send("Runtime.evaluate", {"expression": e, "awaitPromise": True, "returnByValue": True})
        return r.get("result", {}).get("value")
    await send("Runtime.enable"); await send("Network.enable")
    res = {}
    # ensure eureka + agents
    st = await js("(() => { const el=document.querySelector('[data-madoka-switch]'); return el&&el.getAttribute('data-madoka-state'); })()")
    if st != "eureka":
        await js("document.querySelector('[data-madoka-switch] [role=switch]').click(); true")
        for _ in range(60):
            await asyncio.sleep(1)
            s = await js("(() => { const el=document.querySelector('[data-madoka-switch]'); return el?el.getAttribute('data-madoka-state')+'/'+el.getAttribute('data-madoka-phase'):null; })()")
            if s == "eureka/idle": break
    await js("location.hash='#/agents'; true"); await asyncio.sleep(3)
    res["model_hint_absent"] = await js("!(document.body.innerText||'').includes('未绑定模型')")
    res["timeOrigin"] = await js("performance.timeOrigin")
    # open f28 session by title
    opened = await js("""(() => { const els=Array.from(document.querySelectorAll('.draggable-content,[class*=session-item]'));
      const hit=els.find(e=>(e.getAttribute('title')||e.textContent||'').includes('f28-e2e-probe')) || els[0];
      if(!hit) return {opened:false}; const inner=hit.querySelector('[class*=ant-dropdown-trigger]')||hit; inner.click(); return {opened:true, title:(inner.getAttribute('title')||hit.textContent||'').slice(0,40)}; })()""")
    res["open"] = opened
    await asyncio.sleep(6)
    COUNTS = """(() => ({url:location.href, caps:document.querySelectorAll('[data-eureka-capability]').length,
      kinds:Array.from(document.querySelectorAll('[data-eureka-capability]')).map(e=>e.getAttribute('data-eureka-capability')),
      states:document.querySelectorAll('[data-eureka-topic-state]').length,
      msgs:document.querySelectorAll('[class*=message-item],[class*=MessageItem],[data-message-id]').length,
      unbound:(document.body.innerText||'').includes('未绑定模型')}))()"""
    res["after_open"] = await js(COUNTS)
    # open dropdown triggers to reveal menu anchors
    if res["after_open"]["caps"] == 0:
        n = await js("""(() => { const bs=Array.from(document.querySelectorAll('.ant-dropdown-trigger,button,[role=button]'));
          const cands=bs.filter(b=>/more|更多|ellipsis|dropdown|操作/i.test((b.getAttribute('aria-label')||'')+' '+(b.title||'')+' '+String(b.className||'')));
          cands.slice(0,6).forEach(b=>b.click()); return cands.length; })()""")
        await asyncio.sleep(2)
        res["dropdown"] = {"candidates": n, "counts": await js(COUNTS)}
    # click revert if available
    have = (res.get("dropdown", {}).get("counts", {}) or {}).get("caps", 0) > 0 or res["after_open"]["caps"] > 0
    if have:
        ev.clear()
        await js("""(() => { const el=document.querySelector('[data-eureka-capability="revert"]'); if(el) el.click(); return !!el; })()""")
        await asyncio.sleep(2)
        res["revert"] = {"reqs": [e["params"]["request"]["url"] for e in ev if e.get("method")=="Network.requestWillBeSent" and "/api/session/" in e["params"]["request"]["url"]],
                         "resps": [e["params"]["response"]["status"] for e in ev if e.get("method")=="Network.responseReceived" and "/api/session/" in e["params"]["response"]["url"]]}
    # WP3 visibility: set tier command then sage via UI mode tool, recalc compact anchor (menu needs reopen)
    vis = {}
    for tier in ("command", "sage"):
        cur = await js("(() => { const el=document.querySelector('[data-eureka-mode-tool]'); return el?el.getAttribute('data-eureka-tier'):null; })()")
        for _ in range(3):
            if cur == tier: break
            await js("document.querySelector('[data-eureka-mode-tool] [role=switch]').click(); true")
            await asyncio.sleep(2)
            cur = await js("(() => { const el=document.querySelector('[data-eureka-mode-tool]'); return el?el.getAttribute('data-eureka-tier'):null; })()")
        vis[tier] = {"ui_tier": cur, "compact_anchor": await js("document.querySelectorAll('[data-eureka-capability=\"compact\"]').length")}
    res["wp3_visibility"] = vis
    task.cancel(); await asyncio.gather(task, return_exceptions=True); await ws.close()
    return res


r = asyncio.run(main())
(OUT / "f28_live_bound.json").write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
print("model_hint_absent", r.get("model_hint_absent"))
print("open", r.get("open"))
print("after_open", r.get("after_open"))
print("dropdown", r.get("dropdown"))
print("revert", r.get("revert"))
print("wp3", r.get("wp3_visibility"))
