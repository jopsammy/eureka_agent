# -*- coding: utf-8 -*-
"""Exploratory read-only CDP DOM probe of live #/agents page (no side effects)."""
import asyncio, json, urllib.request
import websockets

CDP_HTTP = "http://127.0.0.1:9333/json"

def page_target():
    tabs = json.loads(urllib.request.urlopen(CDP_HTTP, timeout=5).read())
    pages = [t for t in tabs if t.get("type") == "page" and "5173" in (t.get("url") or "")]
    return (pages or [t for t in tabs if t.get("type") == "page"])[0]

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
        if "error" in m: raise RuntimeError("CDP err %s: %s" % (method, m["error"]))
        return m.get("result", {})
    async def ev(self, expr, timeout=25):
        r = await self.send("Runtime.evaluate", {"expression": expr, "awaitPromise": True, "returnByValue": True}, timeout=timeout)
        if r.get("exceptionDetails"): raise RuntimeError("js exc: " + json.dumps(r["exceptionDetails"])[:400])
        return r.get("result", {}).get("value")

EVAL = r"""(()=>{
const out={};
out.hash=location.hash;
out.url=location.href;
// SessionWorkspaceMeta
const meta=document.querySelector('[data-workspace-kind]');
if(meta){
  out.workspace={root:meta.getAttribute('data-workspace-root'),kind:meta.getAttribute('data-workspace-kind'),
    hasWarn:!!meta.querySelector('[data-workspace-warn]'),title:meta.getAttribute('title'),
    text:(meta.textContent||'').replace(/\s+/g,' ').trim().slice(0,200)};
} else { out.workspace=null; }
out.metaCount=document.querySelectorAll('[data-workspace-kind]').length;
// store agents/session
try{
  const st=window.store.getState();
  const ag=st.agents||{};
  out.storeKeys=Object.keys(st).slice(0,40);
  out.agentIds=(ag.agents||ag.list||[]).map(a=>a.id||a.name).slice(0,20);
  out.activeAgentId=ag.activeAgentId||ag.selectedAgentId||null;
  out.sessionCount=(ag.sessions||[]).length;
}catch(e){out.storeErr=String(e);}
// visible agent names / nav
const navtxt=Array.from(document.querySelectorAll('nav,aside,[class*=sidebar],[class*=Sidebar]')).map(e=>(e.textContent||'').replace(/\s+/g,' ').trim()).join(' | ').slice(0,400);
out.navtext=navtxt;
out.bodyHasEureka=/\beureka\b/i.test(document.body.innerText||'');
return out;})()"""

async def main():
    tgt = page_target()
    ws = await websockets.connect(tgt["webSocketDebuggerUrl"], max_size=64*1024*1024)
    cdp = CDP(ws)
    await cdp.send("Runtime.enable")
    res = await cdp.ev(EVAL)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    await ws.close()

asyncio.run(main())
