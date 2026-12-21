# -*- coding: utf-8 -*-
"""f26 C7 回退演练：阻断 /api/governance/mode → 档位必须回滚（故障注入）。"""
import asyncio, json, pathlib, urllib.request
import websockets

OUT = pathlib.Path(r"D:\eureka_agent\test_reports\f26\wp5_mode_ui")
OUT.mkdir(parents=True, exist_ok=True)


def tgt():
    d = json.load(urllib.request.urlopen("http://127.0.0.1:9358/json", timeout=5))
    return [t for t in d if t.get("type") == "page" and "5198" in t.get("url", "")][0]


async def main():
    ws = await websockets.connect(tgt()["webSocketDebuggerUrl"], max_size=1 << 26)
    i = 0; pend = {}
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
        return (await asyncio.wait_for(f, timeout=20)).get("result", {})
    async def js(e):
        r = await send("Runtime.evaluate", {"expression": e, "awaitPromise": True, "returnByValue": True})
        return r.get("result", {}).get("value")
    TIER = """(() => { const el=document.querySelector('[data-eureka-mode-tool]');
      return {tier:el?el.getAttribute('data-eureka-tier'):null, phase:(el&&el.querySelector('[data-madoka-visual]'))?el.querySelector('[data-madoka-visual]').getAttribute('data-madoka-visual'):null,
              visual:el?el.querySelector('[data-madoka-visual]')?.getAttribute('data-madoka-visual'):null}; })()"""
    await send("Runtime.enable"); await send("Network.enable")
    if await js("(() => { const el=document.querySelector('[data-madoka-switch]'); return el&&el.getAttribute('data-madoka-state'); })()") != "eureka":
        await js("document.querySelector('[data-madoka-switch] [role=switch]').click(); true")
        await asyncio.sleep(12)
    await js("location.hash='#/agents'; true"); await asyncio.sleep(2)
    res = {}
    res["before"] = await js(TIER)
    # inject failure: block mode endpoint
    await send("Network.setBlockedURLs", {"urls": ["*api/governance/mode*"]})
    await js("document.querySelector('[data-eureka-mode-tool] [role=switch]').click(); true")
    await asyncio.sleep(3)
    res["after_blocked_click"] = await js(TIER)
    # recover and verify a normal click still works (contrast)
    await send("Network.setBlockedURLs", {"urls": []})
    await js("document.querySelector('[data-eureka-mode-tool] [role=switch]').click(); true")
    await asyncio.sleep(2.5)
    res["after_unblocked_click"] = await js(TIER)
    res["judgments"] = {
        "rollback_on_failure": res["after_blocked_click"]["tier"] == res["before"]["tier"],
        "normal_change_after_recover": res["after_unblocked_click"]["tier"] != res["before"]["tier"],
    }
    res["verdict"] = "green" if all(res["judgments"].values()) else "undecidable"
    task.cancel(); await asyncio.gather(task, return_exceptions=True); await ws.close()
    return res


r = asyncio.run(main())
(OUT / "rollback_drill.json").write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(r, ensure_ascii=False))
