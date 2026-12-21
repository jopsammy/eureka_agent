# -*- coding: utf-8 -*-
"""D-B5-1 探针21：scrollTop setter 拦截 + 调用栈捕获（滚动钉死归因）。"""
import asyncio
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")

import websockets  # noqa: E402

from test_reports.f13_b4_lib import cdp_page  # noqa: E402

HOOK = r"""
(() => {
  const c = document.getElementById('messages');
  if (!c) return 'NO_C';
  if (!window.__d51_st_hook) {
    window.__d51_st_hook = [];
    const proto = Object.getPrototypeOf(c);
    const desc = Object.getOwnPropertyDescriptor(proto, 'scrollTop');
    Object.defineProperty(c, 'scrollTop', {
      get() { return desc.get.call(this); },
      set(v) {
        const stack = (new Error()).stack.split('\n').slice(1, 5).join(' | ').slice(0, 400);
        window.__d51_st_hook.push({ v, at: Date.now(), stack });
        return desc.set.call(this, v);
      },
      configurable: true
    });
  }
  return 'HOOKED';
})()"""

DUMP = r"""
(() => { const h = window.__d51_st_hook || []; window.__d51_st_hook = []; return JSON.stringify(h.slice(-6)); })()"""


async def main():
    page = cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:

        async def ev(id_, expr):
            await ws.send(json.dumps({"id": id_, "method": "Runtime.evaluate",
                                      "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
            while True:
                msg = json.loads(await ws.recv())
                if msg.get("id") == id_:
                    r = msg["result"]
                    if "exceptionDetails" in r:
                        return 'EXC:' + json.dumps(r["exceptionDetails"])[:200]
                    return r["result"]["value"]

        print(await ev(1, HOOK))
        pos = json.loads(await ev(2, '(() => { const c = document.getElementById("messages"); const r = c.getBoundingClientRect(); return JSON.stringify({x: Math.round(r.x+r.width/2), y: Math.round(r.y+r.height/2)}); })()'))
        for i in range(4):
            await ws.send(json.dumps({"id": 100+i, "method": "Input.dispatchMouseEvent",
                                      "params": {"type": "mouseWheel", "x": pos['x'], "y": pos['y'], "deltaX": 0, "deltaY": 600}}))
            await asyncio.sleep(1.0)
            try:
                while True:
                    await asyncio.wait_for(ws.recv(), timeout=0.15)
            except Exception:
                pass
            print(f'wheel {i+1} setters:', await ev(300+i, DUMP))

asyncio.run(main())
