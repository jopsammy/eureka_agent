# -*- coding: utf-8 -*-
"""f26 WP5 通道 B：/#/agents 三档工具 → 桥 /api/governance/mode（共享桥旧码预期 404 回滚）。"""
import asyncio
import base64
import json
import pathlib
import time
import urllib.request

import websockets

CDP_HTTP = "http://127.0.0.1:9358/json"
OUT = pathlib.Path(r"D:\eureka_agent\test_reports\f26\wp5_mode_ui")
OUT.mkdir(parents=True, exist_ok=True)


def target():
    tabs = json.loads(urllib.request.urlopen(CDP_HTTP, timeout=5).read())
    return [t for t in tabs if t.get("type") == "page" and "5198" in t.get("url", "")][0]


class C:
    def __init__(self, ws):
        self.ws = ws
        self.i = 0
        self.p = {}
        self.ev = []
        self.r = asyncio.ensure_future(self._read())

    async def _read(self):
        async for raw in self.ws:
            m = json.loads(raw)
            if "id" in m:
                f = self.p.pop(m["id"], None)
                if f and not f.done():
                    f.set_result(m)
            else:
                self.ev.append(m)

    async def send(self, method, params=None, timeout=15):
        self.i += 1
        f = asyncio.get_event_loop().create_future()
        self.p[self.i] = f
        await self.ws.send(json.dumps({"id": self.i, "method": method, "params": params or {}}))
        m = await asyncio.wait_for(f, timeout=timeout)
        if "error" in m:
            raise RuntimeError(m["error"])
        return m.get("result", {})

    async def js(self, expr, timeout=15):
        r = await self.send("Runtime.evaluate", {"expression": expr, "awaitPromise": True, "returnByValue": True}, timeout)
        if r.get("exceptionDetails"):
            raise RuntimeError(json.dumps(r["exceptionDetails"])[:300])
        return r.get("result", {}).get("value")

    def take(self, method):
        hits = [e for e in self.ev if e.get("method") == method]
        self.ev = [e for e in self.ev if e.get("method") != method]
        return hits

    async def close(self):
        self.r.cancel()
        await asyncio.gather(self.r, return_exceptions=True)


TIER = """(() => {
  const el = document.querySelector('[data-eureka-mode-tool]');
  return { exists: !!el, count: document.querySelectorAll('[data-eureka-mode-tool]').length,
           tier: el ? el.getAttribute('data-eureka-tier') : null,
           label: el ? (el.textContent || '').trim() : null,
           visual: el ? (el.querySelector('[data-madoka-visual]')||{}).getAttribute?.call(el.querySelector('[data-madoka-visual]'),'data-madoka-visual') : null,
           url: location.href };
})()"""


async def main():
    t = target()
    ws = await websockets.connect(t["webSocketDebuggerUrl"], max_size=64 * 1024 * 1024)
    c = C(ws)
    res = {"target": t.get("url"), "verdict": "undecidable"}
    try:
        await c.send("Runtime.enable")
        await c.send("Network.enable")
        await c.js("location.hash='#/agents'; true")
        await asyncio.sleep(2.5)
        before = await c.js(TIER)
        res["selfcheck"] = {"mode_tool_hits": before.get("count", 0), "before": before}
        if not before.get("exists"):
            res["error"] = "mode tool absent on /#/agents"
            return res

        c.take("Network.requestWillBeSent")
        c.take("Network.responseReceived")
        clicks = []
        # 连点三档（sage->command->madness->sage），每次观察请求与最终档位
        for step in range(3):
            await c.js("document.querySelector('[data-eureka-mode-tool] [role=switch]').click(); true")
            await asyncio.sleep(2.2)
            cur = await c.js(TIER)
            reqs = [
                {"url": e["params"]["request"]["url"], "method": e["params"]["request"]["method"]}
                for e in c.take("Network.requestWillBeSent")
                if "/api/governance/mode" in e["params"]["request"]["url"]
            ]
            resps = [
                {"url": e["params"]["response"]["url"], "status": e["params"]["response"]["status"]}
                for e in c.take("Network.responseReceived")
                if "/api/governance/mode" in e["params"]["response"]["url"]
            ]
            clicks.append({"step": step + 1, "tier_after": cur.get("tier"), "label": cur.get("label"),
                           "requests": reqs, "responses": resps})
        res["clicks"] = clicks
        final = await c.js(TIER)
        res["final"] = final

        shot = await c.send("Page.captureScreenshot", {"format": "png"}, timeout=20)
        p = OUT / "wp5_mode_tool.png"
        p.write_bytes(base64.b64decode(shot["data"]))
        res["screenshot"] = str(p)

        observed = any(c1["requests"] for c1 in clicks)
        res["verdict"] = "green" if (res["selfcheck"]["mode_tool_hits"] > 0 and observed) else "undecidable"
    finally:
        await c.close()
        await ws.close()
    return res


if __name__ == "__main__":
    r = asyncio.run(main())
    (OUT / "channel_b_wp5.json").write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
    print("VERDICT", r.get("verdict"))
    print("tier_before", (r.get("selfcheck") or {}).get("before", {}).get("tier"))
    for c1 in r.get("clicks", []):
        print("step", c1["step"], "tier_after", c1["tier_after"], "req", [x["url"] for x in c1["requests"]],
              "resp", [(x["status"]) for x in c1["responses"]])
    print("final", (r.get("final") or {}).get("tier"))
