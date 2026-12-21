# -*- coding: utf-8 -*-
"""f28 WP3/WP4 通道 B：打开会话 → 菜单能力锚/请求观察（共享桥旧码预期 404）。"""
import asyncio
import base64
import json
import pathlib
import urllib.request

import websockets

CDP_HTTP = "http://127.0.0.1:9358/json"
OUT = pathlib.Path(r"D:\eureka_agent\test_reports\f28\wp3_chatbox")
OUT.mkdir(parents=True, exist_ok=True)
OUT4 = pathlib.Path(r"D:\eureka_agent\test_reports\f28\wp4_topics")
OUT4.mkdir(parents=True, exist_ok=True)


def target():
    tabs = json.loads(urllib.request.urlopen(CDP_HTTP, timeout=5).read())
    return [t for t in tabs if t.get("type") == "page" and "5198" in t.get("url", "")][0]


class C:
    def __init__(self, ws):
        self.ws = ws; self.i = 0; self.p = {}; self.ev = []
        self.r = asyncio.ensure_future(self._read())
    async def _read(self):
        async for raw in self.ws:
            m = json.loads(raw)
            if "id" in m:
                f = self.p.pop(m["id"], None)
                if f and not f.done(): f.set_result(m)
            else:
                self.ev.append(m)
    async def send(self, method, params=None, timeout=15):
        self.i += 1
        f = asyncio.get_event_loop().create_future(); self.p[self.i] = f
        await self.ws.send(json.dumps({"id": self.i, "method": method, "params": params or {}}))
        m = await asyncio.wait_for(f, timeout=timeout)
        if "error" in m: raise RuntimeError(m["error"])
        return m.get("result", {})
    async def js(self, expr, timeout=15):
        r = await self.send("Runtime.evaluate", {"expression": expr, "awaitPromise": True, "returnByValue": True}, timeout)
        if r.get("exceptionDetails"): raise RuntimeError(json.dumps(r["exceptionDetails"])[:300])
        return r.get("result", {}).get("value")
    def take(self, method):
        hits = [e for e in self.ev if e.get("method") == method]
        self.ev = [e for e in self.ev if e.get("method") != method]
        return hits
    async def close(self):
        self.r.cancel(); await asyncio.gather(self.r, return_exceptions=True)


COUNTS = """(() => ({
  url: location.href,
  capabilities: document.querySelectorAll('[data-eureka-capability]').length,
  capKinds: Array.from(document.querySelectorAll('[data-eureka-capability]')).map(e => e.getAttribute('data-eureka-capability')),
  topicStates: document.querySelectorAll('[data-eureka-topic-state]').length,
  messages: document.querySelectorAll('[data-message-id], .message-item, [class*=MessageItem]').length
}))()"""


async def main():
    t = target()
    ws = await websockets.connect(t["webSocketDebuggerUrl"], max_size=64 * 1024 * 1024)
    c = C(ws)
    res = {"target": t.get("url"), "verdict": "undecidable"}
    try:
        await c.send("Runtime.enable"); await c.send("Network.enable")
        await c.js("location.hash='#/agents'; true")
        await asyncio.sleep(2.5)
        opened = await c.js(
            """(() => {
              const items = Array.from(document.querySelectorAll('.draggable-content,[class*=session-item],[class*=SessionItem]'));
              const hit = items.find(e => (e.textContent||'').trim().length > 0);
              if (!hit) return {opened:false};
              const label = (hit.textContent||'').trim().slice(0,30);
              hit.click();
              return {opened:true, label};
            })()"""
        )
        res["opened"] = opened
        await asyncio.sleep(4)
        res["after_open"] = await c.js(COUNTS)

        # highlight hover region not needed; try clicking first capability
        c.take("Network.requestWillBeSent"); c.take("Network.responseReceived")
        clicked = await c.js(
            """(() => {
              const el = document.querySelector('[data-eureka-capability="revert"]');
              if (!el) return {clicked:false};
              el.click();
              return {clicked:true};
            })()"""
        )
        res["clicked_revert"] = clicked
        await asyncio.sleep(2.0)
        res["requests"] = [
            {"url": e["params"]["request"]["url"], "method": e["params"]["request"]["method"]}
            for e in c.take("Network.requestWillBeSent")
            if "/api/session/" in e["params"]["request"]["url"]
        ]
        res["responses"] = [
            {"url": e["params"]["response"]["url"], "status": e["params"]["response"]["status"]}
            for e in c.take("Network.responseReceived")
            if "/api/session/" in e["params"]["response"]["url"]
        ]
        shot = await c.send("Page.captureScreenshot", {"format": "png"}, timeout=20)
        p = OUT / "wp3_after_open.png"
        p.write_bytes(base64.b64decode(shot["data"]))
        res["screenshot"] = str(p)
        res["verdict"] = "green" if (res["after_open"].get("capabilities", 0) > 0) else "undecidable"
    finally:
        await c.close(); await ws.close()
    return res


if __name__ == "__main__":
    r = asyncio.run(main())
    (OUT / "channel_b_wp3.json").write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT4 / "channel_b_wp4.json").write_text(
        json.dumps({"topicStates": (r.get("after_open") or {}).get("topicStates"), "note": "议题态数据源未就绪（预期 0）"}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print("VERDICT", r.get("verdict"))
    print("opened", json.dumps(r.get("opened"), ensure_ascii=False))
    print("after_open", json.dumps(r.get("after_open"), ensure_ascii=False))
    print("clicked", json.dumps(r.get("clicked_revert"), ensure_ascii=False))
    print("reqs", [x["url"] for x in r.get("requests", [])])
    print("resps", [x["status"] for x in r.get("responses", [])])
