"""debug-blackbox-bringup-flash · Phase 4：修复后红绿对照（绿侧）。

与 Phase 3 同法：字节级重写 dist/index.js → 观察 HMR 重挂后演出是否重弹。
红侧（Phase 3，修复前）：重写 → bringup 重现（t+1s true → t+3s false）。
绿侧（本 Phase，修复后）：重写 → 不重现；sessionStorage 守卫键在位。
"""

import asyncio
import json
import urllib.request

import websockets

P = r"d:\eureka_agent\modules\模块10_黑盒真相感知\dist\index.js"

PRE = r"""
(() => JSON.stringify({
  bbAll: document.querySelectorAll('[data-blackbox]').length,
  bringup: !!document.querySelector('[data-blackbox="bringup"]'),
  guardKey: (() => { try { return sessionStorage.getItem('eureka.blackbox.bringup.done.v1') } catch { return 'ERR' } })(),
  marker: (window.__bbP4 ??= Math.random().toString(36).slice(2))
}))()
"""

CHECK = r"""
(() => JSON.stringify({
  bbAll: document.querySelectorAll('[data-blackbox]').length,
  bringup: !!document.querySelector('[data-blackbox="bringup"]'),
  guardKey: (() => { try { return sessionStorage.getItem('eureka.blackbox.bringup.done.v1') } catch { return 'ERR' } })(),
  marker: window.__bbP4 ?? null
}))()
"""


def rewrite_bytes(path: str) -> None:
    data = open(path, "rb").read()
    open(path, "wb").write(data)
    print(f"[fs] rewrote (byte-identical) {path} ({len(data)}B)")


async def ev(ws, eid, expr):
    await ws.send(json.dumps({"id": eid, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "returnByValue": True}}))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == eid:
            res = msg["result"]
            if "exceptionDetails" in res:
                return {"__exc": json.dumps(res["exceptionDetails"])[:300]}
            return json.loads(res["result"]["value"])


async def main() -> None:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
        print("[pre]", json.dumps(await ev(ws, 1, PRE)))
        rewrite_bytes(P)
        flashed = False
        for i in range(8):
            await asyncio.sleep(1)
            r = await ev(ws, 10 + i, CHECK)
            print(f"  t+{i+1}s:", json.dumps(r))
            if r.get("bringup"):
                flashed = True
        print(">>> GREEN（守卫生效，未重弹）" if not flashed else ">>> 仍重弹（守卫未生效）")


asyncio.run(main())
