# -*- coding: utf-8 -*-
"""遍历会话列表打开，直到 menubar 锚点出现。"""
import asyncio, json, pathlib, urllib.request
import websockets

OUT = pathlib.Path(r"D:\eureka_agent\test_reports\f28\wp3_chatbox")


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
    res = {"tries": []}
    if await js("(() => { const el=document.querySelector('[data-madoka-switch]'); return el&&el.getAttribute('data-madoka-state'); })()") != "eureka":
        await js("document.querySelector('[data-madoka-switch] [role=switch]').click(); true")
        await asyncio.sleep(12)
    await js("location.hash='#/agents'; true"); await asyncio.sleep(3)
    res["count"] = await js("document.querySelectorAll('.draggable-content,[class*=session-item]').length")
    for idx in range(min(6, int(res["count"] or 0))):
        await js(f"""(() => {{ const els=Array.from(document.querySelectorAll('.draggable-content,[class*=session-item]')); const el=els[{idx}]; if(el) el.click(); return !!el; }})()""")
        await asyncio.sleep(4)
        d = await js("""(() => ({caps:document.querySelectorAll('[data-eureka-capability]').length,
          menuOpen: document.querySelectorAll('.ant-dropdown:not(.ant-dropdown-hidden)').length,
          msgs: document.querySelectorAll('[data-message-id],[class*=message-item],[class*=MessageItem]').length,
          url: location.href}))()""")
        res["tries"].append({"idx": idx, **d})
        if d["caps"] > 0:
            break
    if not any(t["caps"] > 0 for t in res["tries"]):
        # open dropdown triggers
        n = await js("""(() => { const bs=Array.from(document.querySelectorAll('button,[role=button]'));
          const cands=bs.filter(b=>/more|更多|ellipsis|dropdown/i.test((b.getAttribute('aria-label')||'')+' '+(b.title||'')+' '+String(b.className||'')));
          cands.slice(0,5).forEach(b=>b.click()); return cands.length; })()""")
        await asyncio.sleep(2)
        res["after_dropdown"] = {"candidates": n, **await js("""(() => ({caps:document.querySelectorAll('[data-eureka-capability]').length,
          kinds:Array.from(document.querySelectorAll('[data-eureka-capability]')).map(e=>e.getAttribute('data-eureka-capability')),
          states:document.querySelectorAll('[data-eureka-topic-state]').length}))()""")}
    # click revert if present
    if any(t["caps"] > 0 for t in res["tries"]) or (res.get("after_dropdown") or {}).get("caps", 0) > 0:
        ev.clear()
        got = await js("""(() => { const el=document.querySelector('[data-eureka-capability="revert"]'); if(!el) return false; el.click(); return true; })()""")
        await asyncio.sleep(2)
        res["revert_clicked"] = got
        res["requests"] = [{"url": e["params"]["request"]["url"], "method": e["params"]["request"]["method"]} for e in ev if e.get("method") == "Network.requestWillBeSent" and "/api/session/" in e["params"]["request"]["url"]]
        res["responses"] = [{"url": e["params"]["response"]["url"], "status": e["params"]["response"]["status"]} for e in ev if e.get("method") == "Network.responseReceived" and "/api/session/" in e["params"]["response"]["url"]]
    task.cancel(); await asyncio.gather(task, return_exceptions=True); await ws.close()
    return res


r = asyncio.run(main())
(OUT / "f28_ui_iterate.json").write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
print("count", r.get("count"))
for t in r.get("tries", []):
    print("try", t["idx"], "caps", t["caps"], "msgs", t["msgs"], "url", t["url"].split("#")[-1])
print("dropdown", r.get("after_dropdown"))
print("revert", r.get("revert_clicked"), "reqs", [x["url"] for x in r.get("requests", [])], "resps", [x["status"] for x in r.get("responses", [])])
