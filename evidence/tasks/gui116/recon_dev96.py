# -*- coding: utf-8 -*-
"""GUI-116 real-machine recon for dev-96 (CDP 9429 / vite 5269)."""
from __future__ import annotations
import asyncio, json, os, sys, time, urllib.request, base64
import websockets

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

CDP_HTTP = "http://127.0.0.1:9429/json"
VITE = "5269"


class CDP:
    def __init__(self, ws):
        self.ws = ws; self._id = 0; self._pending = {}
        self._reader = asyncio.ensure_future(self._loop())
    async def _loop(self):
        try:
            async for raw in self.ws:
                m = json.loads(raw)
                if "id" in m:
                    f = self._pending.pop(m["id"], None)
                    if f and not f.done():
                        f.set_result(m)
        except Exception:
            pass
    async def send(self, method, params=None, timeout=25):
        self._id += 1; mid = self._id
        fut = asyncio.get_event_loop().create_future(); self._pending[mid] = fut
        await self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        m = await asyncio.wait_for(fut, timeout=timeout)
        if "error" in m:
            raise RuntimeError("CDP err %s: %s" % (method, m["error"]))
        return m.get("result", {})
    async def ev(self, expr, timeout=25):
        r = await self.send("Runtime.evaluate", {"expression": expr, "awaitPromise": True, "returnByValue": True}, timeout=timeout)
        if r.get("exceptionDetails"):
            raise RuntimeError("js exc: " + json.dumps(r["exceptionDetails"])[:600])
        return r.get("result", {}).get("value")
    async def shot(self, path):
        r = await self.send("Page.captureScreenshot", {"format": "png"}, timeout=20)
        data = r.get("data")
        if data:
            open(path, "wb").write(base64.b64decode(data))
            return True
        return False


def page_target():
    tabs = json.loads(urllib.request.urlopen(CDP_HTTP, timeout=5).read())
    pages = [t for t in tabs if t.get("type") == "page" and VITE in (t.get("url") or "")]
    return (pages or [t for t in tabs if t.get("type") == "page"])[0]


async def connect():
    tgt = page_target()
    ws = await websockets.connect(tgt["webSocketDebuggerUrl"], max_size=64 * 1024 * 1024)
    cdp = CDP(ws)
    await cdp.send("Runtime.enable")
    try:
        await cdp.send("Page.enable")
    except Exception:
        pass
    return cdp, ws, tgt


async def main():
    cdp, ws, tgt = await connect()
    print("target", tgt.get("url"))
    info = await cdp.ev(r"""(()=>{
      let st={};try{st=window.store.getState();}catch(e){}
      const chat=st.runtime&&st.runtime.chat||{};
      const m=chat.activeSessionIdMap||{};
      const sid=chat.activeAgentId?(m[chat.activeAgentId]||null):null;
      return {hash:location.hash, activeAgentId:chat.activeAgentId||null, sid,
        textareas:document.querySelectorAll('textarea').length,
        sendBtns:document.querySelectorAll('.icon-ic_send').length,
        sessions:document.querySelectorAll('[data-testid^="session-item-"]').length,
        panelToggle:!!document.querySelector('[data-testid="ide-panel-toggle"]'),
        panelNodes:document.querySelectorAll('[data-testid^="ide-panel-"]').length,
        sessionDiffBtn:!!document.querySelector('[data-testid="ide-panel-session-diff"]')};
    })()""")
    print(json.dumps(info, ensure_ascii=False, indent=1))
    await ws.close()

if __name__ == "__main__":
    asyncio.run(main())
