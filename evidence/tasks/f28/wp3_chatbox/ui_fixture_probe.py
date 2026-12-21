# -*- coding: utf-8 -*-
"""f28 UI fixture 补证：新建会话 → 发消息 → menubar 锚点 → 点击回滚。"""
import asyncio
import json
import pathlib
import time
import urllib.request

import websockets

OUT = pathlib.Path(r"D:\eureka_agent\test_reports\f28\wp3_chatbox")
OUT.mkdir(parents=True, exist_ok=True)
T0 = time.monotonic()


def tgt():
    d = json.load(urllib.request.urlopen("http://127.0.0.1:9358/json", timeout=5))
    return [t for t in d if t.get("type") == "page" and "5198" in t.get("url", "")][0]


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

    async def send(self, method, params=None, timeout=20):
        self.i += 1; f = asyncio.get_event_loop().create_future(); self.p[self.i] = f
        await self.ws.send(json.dumps({"id": self.i, "method": method, "params": params or {}}))
        m = await asyncio.wait_for(f, timeout=timeout)
        if "error" in m: raise RuntimeError(m["error"])
        return m.get("result", {})

    async def js(self, expr, timeout=20):
        r = await self.send("Runtime.evaluate", {"expression": expr, "awaitPromise": True, "returnByValue": True}, timeout)
        if r.get("exceptionDetails"): raise RuntimeError(json.dumps(r["exceptionDetails"])[:300])
        return r.get("result", {}).get("value")

    def take(self, method):
        hits = [e for e in self.ev if e.get("method") == method]
        self.ev = [e for e in self.ev if e.get("method") != method]
        return hits

    async def close(self):
        self.r.cancel(); await asyncio.gather(self.r, return_exceptions=True)


DUMP = """(() => ({
  url: location.href,
  timeOrigin: performance.timeOrigin,
  switches: document.querySelectorAll('[data-madoka-switch]').length,
  textareas: document.querySelectorAll('textarea,[contenteditable=true]').length,
  sessions: document.querySelectorAll('.draggable-content,[class*=session-item]').length,
  caps: document.querySelectorAll('[data-eureka-capability]').length,
  states: document.querySelectorAll('[data-eureka-topic-state]').length,
  modeTool: document.querySelectorAll('[data-eureka-mode-tool]').length,
  buttons: Array.from(document.querySelectorAll('button')).map(b=>(b.getAttribute('aria-label')||'')+'|'+(b.textContent||'').trim().slice(0,16)).filter(x=>x!=='|').slice(0,50)
}))()"""


async def main():
    t = tgt(); ws = await websockets.connect(t["webSocketDebuggerUrl"], max_size=1 << 26)
    c = C(ws); res = {"steps": []}
    try:
        await c.send("Runtime.enable"); await c.send("Network.enable")
        st = await c.js("(() => { const el=document.querySelector('[data-madoka-switch]'); return el?el.getAttribute('data-madoka-state'):null; })()")
        if st != "eureka":
            await c.js("document.querySelector('[data-madoka-switch] [role=switch]').click(); true")
            for _ in range(60):
                await asyncio.sleep(1)
                s = await c.js("(() => { const el=document.querySelector('[data-madoka-switch]'); return el?el.getAttribute('data-madoka-state')+'/'+el.getAttribute('data-madoka-phase'):null; })()")
                if s == "eureka/idle": break
        await c.js("location.hash='#/agents'; true")
        await asyncio.sleep(3)
        res["steps"].append({"name": "agents", "dump": await c.js(DUMP)})

        # create a new session via UI
        clicked_add = await c.js("""(() => { const bs=Array.from(document.querySelectorAll('button,[role=button],.draggable-content'));
          const hit=bs.find(b=>/添加会话|新建会话|new session/i.test((b.getAttribute('aria-label')||'')+' '+(b.title||'')+' '+(b.textContent||'')));
          if(!hit) return false; hit.click(); return true; })()""")
        res["add_clicked"] = clicked_add
        await asyncio.sleep(3)
        res["steps"].append({"name": "after_add", "dump": await c.js(DUMP)})

        # focus editable and insert text via CDP
        focused = await c.js("""(() => { const el=document.querySelector('textarea,[contenteditable=true]');
          if(!el) return false; el.focus(); return true; })()""")
        res["focused"] = focused
        if focused:
            await c.send("Input.insertText", {"text": "只回复 OK 两个字母，不要其他内容。"})
            await c.send("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13})
            await c.send("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13})
            # wait for message/menubar
            for _ in range(60):
                await asyncio.sleep(2)
                d = await c.js(DUMP)
                if d.get("caps", 0) > 0 or d.get("sessions", 0) > 0 and d.get("caps", 0) > 0:
                    break
            res["steps"].append({"name": "after_prompt", "dump": await c.js(DUMP)})

        # if caps still 0, try open dropdown triggers near messages
        if (res["steps"][-1]["dump"].get("caps", 0) == 0):
            opened = await c.js("""(() => { const bs=Array.from(document.querySelectorAll('button,[role=button]'));
              const cands=bs.filter(b=>/more|更多|ellipsis|\\.\\.\\./i.test((b.getAttribute('aria-label')||'')+' '+(b.title||''))); 
              cands.slice(0,3).forEach(b=>b.click()); return cands.length; })()""")
            res["dropdown_candidates"] = opened
            await asyncio.sleep(2)
            res["steps"].append({"name": "after_dropdown", "dump": await c.js(DUMP)})

        # click revert capability if present
        c.take("Network.requestWillBeSent"); c.take("Network.responseReceived")
        clicked_revert = await c.js("""(() => { const el=document.querySelector('[data-eureka-capability="revert"]');
          if(!el) return false; el.click(); return true; })()""")
        res["revert_clicked"] = clicked_revert
        await asyncio.sleep(2)
        res["requests"] = [{"url": e["params"]["request"]["url"], "method": e["params"]["request"]["method"]}
                           for e in c.take("Network.requestWillBeSent") if "/api/session/" in e["params"]["request"]["url"]]
        res["responses"] = [{"url": e["params"]["response"]["url"], "status": e["params"]["response"]["status"]}
                            for e in c.take("Network.responseReceived") if "/api/session/" in e["params"]["response"]["url"]]
        res["final"] = await c.js(DUMP)
    finally:
        await c.close(); await ws.close()
    return res


if __name__ == "__main__":
    r = asyncio.run(main())
    (OUT / "f28_ui_fixture.json").write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
    for s in r["steps"]:
        d = s["dump"]
        print(s["name"], "url", d["url"].split("#")[-1], "sessions", d["sessions"], "caps", d["caps"], "states", d["states"],
              "textareas", d["textareas"], "modeTool", d["modeTool"])
    print("add", r.get("add_clicked"), "focus", r.get("focused"), "revert", r.get("revert_clicked"))
    print("reqs", [x["url"] for x in r.get("requests", [])])
    print("resps", [x["status"] for x in r.get("responses", [])])
