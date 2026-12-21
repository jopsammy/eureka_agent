# -*- coding: utf-8 -*-
"""f26 WP5 成功路径 + WP8 六组合（共享桥新码；offset 25 / CDP 9358）。"""
import asyncio
import json
import pathlib
import time
import urllib.request

import websockets

CDP_HTTP = "http://127.0.0.1:9358/json"
OUT = pathlib.Path(r"D:\eureka_agent\test_reports\f26\wp8_matrix")
OUT.mkdir(parents=True, exist_ok=True)
T0 = time.monotonic()


def target():
    tabs = json.loads(urllib.request.urlopen(CDP_HTTP, timeout=5).read())
    return [t for t in tabs if t.get("type") == "page" and "5198" in t.get("url", "")][0]


class C:
    def __init__(self, ws):
        self.ws = ws; self.i = 0; self.p = {}
        self.r = asyncio.ensure_future(self._read())

    async def _read(self):
        async for raw in self.ws:
            m = json.loads(raw)
            if "id" in m:
                f = self.p.pop(m["id"], None)
                if f and not f.done():
                    f.set_result(m)

    async def send(self, method, params=None, timeout=20):
        self.i += 1
        f = asyncio.get_event_loop().create_future(); self.p[self.i] = f
        await self.ws.send(json.dumps({"id": self.i, "method": method, "params": params or {}}))
        m = await asyncio.wait_for(f, timeout=timeout)
        if "error" in m:
            raise RuntimeError(m["error"])
        return m.get("result", {})

    async def js(self, expr, timeout=20):
        r = await self.send("Runtime.evaluate", {"expression": expr, "awaitPromise": True, "returnByValue": True}, timeout)
        if r.get("exceptionDetails"):
            raise RuntimeError(json.dumps(r["exceptionDetails"])[:300])
        return r.get("result", {}).get("value")

    async def close(self):
        self.r.cancel(); await asyncio.gather(self.r, return_exceptions=True)


STATE = """(() => { const el=document.querySelector('[data-madoka-switch]');
 return {count:document.querySelectorAll('[data-madoka-switch]').length,
 state:el?el.getAttribute('data-madoka-state'):null, phase:el?el.getAttribute('data-madoka-phase'):null,
 url:location.href, bogus:document.querySelectorAll('[data-eureka-visibility-bogus]').length}; })()"""

TIER = """(() => { const el=document.querySelector('[data-eureka-mode-tool]');
 return {count:document.querySelectorAll('[data-eureka-mode-tool]').length,
 tier:el?el.getAttribute('data-eureka-tier'):null, label:el?(el.textContent||'').trim():null}; })()"""

BRIDGE = """(async () => { try { const r = await fetch('http://127.0.0.1:8770/api/governance/mode',{cache:'no-store'});
 const j = await r.json(); return {status:r.status, data:j.data||null}; } catch(e){ return {error:String(e)}; } })()"""


async def wait_state(c, want, timeout):
    t = time.monotonic()
    last = None
    while time.monotonic() - t < timeout:
        last = await c.js(STATE)
        if last.get("state") == want and last.get("phase") == "idle":
            return last
        await asyncio.sleep(0.4)
    return last


async def ensure_tier(c, want, log):
    cur = await c.js(TIER)
    if not cur.get("count"):
        return None
    for _ in range(3):
        if cur.get("tier") == want:
            return cur
        await c.js("document.querySelector('[data-eureka-mode-tool] [role=switch]').click(); true")
        await asyncio.sleep(2.0)
        cur = await c.js(TIER)
    return cur


async def main():
    t = target()
    ws = await websockets.connect(t["webSocketDebuggerUrl"], max_size=64 * 1024 * 1024)
    c = C(ws)
    res = {"instance": "dev-25", "bridge": "8770 pid 39560", "steps": [], "matrix": {}, "verdict": "undecidable"}
    try:
        await c.send("Runtime.enable")
        await c.js("location.hash='#/agents'; true")
        await asyncio.sleep(3)
        res["selfcheck"] = {"state": await c.js(STATE), "tier": await c.js(TIER)}
        if res["selfcheck"]["state"].get("state") != "eureka":
            await c.js("document.querySelector('[data-madoka-switch] [role=switch]').click(); true")
            await wait_state(c, "eureka", 60)
            await c.js("location.hash='#/agents'; true")
            await asyncio.sleep(2)
            res["selfcheck"]["after_engage"] = {"state": await c.js(STATE), "tier": await c.js(TIER)}

        # WP5 success path: sage -> command -> madness -> sage
        seq = []
        for want in ("command", "madness", "sage"):
            got = await ensure_tier(c, want, res["steps"])
            br = await c.js(BRIDGE)
            seq.append({"want": want, "ui": got, "bridge": br})
        res["wp5"] = seq

        # WP8: 3 tiers x 2 outer
        for tier in ("sage", "command", "madness"):
            await ensure_tier(c, tier, res["steps"])
            st = await wait_state(c, "eureka", 45)
            br = await c.js(BRIDGE)
            res["matrix"][f"eureka/{tier}"] = {"state": st, "tier": await c.js(TIER), "bridge": br}

            await c.js("document.querySelector('[data-madoka-switch] [role=switch]').click(); true")
            st2 = await wait_state(c, "chatbox", 15)
            res["matrix"][f"chat/{tier}"] = {"state": st2, "tier": await c.js(TIER), "bridge": await c.js(BRIDGE)}

            await c.js("document.querySelector('[data-madoka-switch] [role=switch]').click(); true")
            await wait_state(c, "eureka", 45)

        # restore sage
        await ensure_tier(c, "sage", res["steps"])
        res["final_tier"] = await c.js(TIER)
        res["final_bridge"] = await c.js(BRIDGE)
        res["negative_control"] = {"bogus_hits": res["selfcheck"]["state"].get("bogus", 0),
                                   "positive_hits": res["selfcheck"]["state"].get("count", 0)}
        ok = (
            res["negative_control"]["positive_hits"] > 0
            and res["negative_control"]["bogus_hits"] == 0
            and all(x["ui"] and x["ui"].get("tier") == x["want"] for x in res["wp5"])
            and all(v["state"] and v["state"].get("state") == k.split("/")[0] for k, v in res["matrix"].items())
        )
        res["verdict"] = "green" if ok else "partial"
    finally:
        await c.close(); await ws.close()
    return res


if __name__ == "__main__":
    r = asyncio.run(main())
    (OUT / "channel_b_wp5_wp8_bridge_new.json").write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
    print("VERDICT", r.get("verdict"))
    print("selfcheck", json.dumps(r.get("selfcheck"), ensure_ascii=False)[:300])
    for x in r.get("wp5", []):
        print("wp5", x["want"], "ui=", (x["ui"] or {}).get("tier"), "bridge=", (x["bridge"] or {}).get("data", {}).get("mode") if isinstance(x["bridge"], dict) else x["bridge"])
    for k, v in r.get("matrix", {}).items():
        print("mx", k, (v["state"] or {}).get("state"), "tier=", (v["tier"] or {}).get("tier"), "bridge=", (v["bridge"] or {}).get("data", {}).get("mode") if isinstance(v.get("bridge"), dict) else v.get("bridge"))
    print("final", (r.get("final_tier") or {}).get("tier"), r.get("negative_control"))
