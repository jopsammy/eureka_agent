# -*- coding: utf-8 -*-
"""WP5 模式工具定位探针：在 /#/agents 尝试新建/打开会话后找 [data-eureka-mode-tool]。"""
import asyncio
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
        self.r = asyncio.ensure_future(self._read())

    async def _read(self):
        async for raw in self.ws:
            m = json.loads(raw)
            if "id" in m:
                f = self.p.pop(m["id"], None)
                if f and not f.done():
                    f.set_result(m)

    async def send(self, method, params=None, timeout=15):
        self.i += 1
        f = asyncio.get_event_loop().create_future()
        self.p[self.i] = f
        await self.ws.send(json.dumps({"id": self.i, "method": method, "params": params or {}}))
        m = await asyncio.wait_for(f, timeout=timeout)
        if "error" in m:
            raise RuntimeError(m["error"])
        return m.get("result", {})

    async def ev(self, expr, timeout=15):
        r = await self.send("Runtime.evaluate", {"expression": expr, "awaitPromise": True, "returnByValue": True}, timeout)
        if r.get("exceptionDetails"):
            raise RuntimeError(json.dumps(r["exceptionDetails"])[:300])
        return r.get("result", {}).get("value")

    async def close(self):
        self.r.cancel()
        await asyncio.gather(self.r, return_exceptions=True)


DUMP = """(() => {
  const btns = Array.from(document.querySelectorAll('button,[role=button],a')).slice(0, 400).map((b) => ({
    text: (b.textContent || '').trim().slice(0, 30),
    aria: b.getAttribute('aria-label') || '',
    title: b.getAttribute('title') || '',
    testid: b.getAttribute('data-testid') || b.getAttribute('data-test-id') || '',
    cls: (b.className && String(b.className).slice(0, 60)) || ''
  })).filter(x => x.text || x.aria || x.title || x.testid);
  return {
    url: location.href,
    modeTool: document.querySelectorAll('[data-eureka-mode-tool]').length,
    inputbar: document.querySelectorAll('[data-testid*=input], .inputbar, [class*=Inputbar]').length,
    buttons: btns.slice(0, 80)
  };
})()"""


async def main():
    t = target()
    ws = await websockets.connect(t["webSocketDebuggerUrl"], max_size=64 * 1024 * 1024)
    c = C(ws)
    res = {"target": t.get("url"), "steps": []}
    try:
        await c.send("Runtime.enable")
        await c.ev("location.hash='#/agents'; true")
        await asyncio.sleep(3)
        res["steps"].append({"name": "agents", "dump": await c.ev(DUMP)})

        # try click likely "new session" controls
        clicked = await c.ev(
            """(() => {
              const cands = Array.from(document.querySelectorAll('button,[role=button]'));
              const hit = cands.find(b => /new|新建|创建|add|plus/i.test((b.getAttribute('aria-label')||'') + ' ' + (b.getAttribute('title')||'') + ' ' + (b.textContent||'')));
              if (!hit) return {clicked:false};
              const label = (hit.getAttribute('aria-label')||'') + '|' + (hit.getAttribute('title')||'') + '|' + (hit.textContent||'').trim().slice(0,20);
              hit.click();
              return {clicked:true, label};
            })()"""
        )
        res["clicked"] = clicked
        await asyncio.sleep(4)
        res["steps"].append({"name": "after_new_click", "dump": await c.ev(DUMP)})
    finally:
        await c.close()
        await ws.close()
    return res


if __name__ == "__main__":
    r = asyncio.run(main())
    (OUT / "wp5_locate.json").write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(r, ensure_ascii=False, indent=2)[:6000])
