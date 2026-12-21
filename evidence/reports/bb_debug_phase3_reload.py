"""debug-blackbox-bringup-flash · Phase 3：受控实验——dist 重写（字节不变）→ 整页 reload？

H8：cherry dev 的 vite 把 @eureka/blackbox（=模块10 dist/index.js，经 alias）纳入模块图，
文件变化（即使内容逐字节相同）→ HMR 无 accept 边界 → vite full-reload → 页面重载 →
blackbox 模块重新求值 → 演出重新弹出（=「一闪而过弹出大量东西」）。

步骤：① 标记 window.__bbMarker + 读 navigation 类型；② 字节级重写 dist/index.js；
③ 轮询 12s：marker 消失 = 页面已整页 reload（红）；对照：重写 dist/index.cjs（不在
renderer 模块图）→ 不应触发 reload（绿）。
"""

import asyncio
import json
import time
import urllib.request

import websockets

P = r"d:\eureka_agent\modules\模块10_黑盒真相感知\dist\index.js"
P_CJS = r"d:\eureka_agent\modules\模块10_黑盒真相感知\dist\index.cjs"

MARK = r"""
(() => {
  window.__bbMarker = window.__bbMarker ?? { id: Math.random().toString(36).slice(2), reloads: (window.__bbMarker?.reloads ?? 0) + 1 };
  const nav = performance.getEntriesByType('navigation')[0];
  return JSON.stringify({ marker: window.__bbMarker.id, navType: nav?.type ?? null, t: Date.now() });
})()
"""

CHECK = r"""
(() => JSON.stringify({
  marker: window.__bbMarker?.id ?? null,
  bbAll: document.querySelectorAll('[data-blackbox]').length,
  bringup: !!document.querySelector('[data-blackbox="bringup"]')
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
        print("[1] baseline:", json.dumps(await ev(ws, 1, MARK)))
        print("[2] rewrite dist/index.js (in renderer module graph)")
        rewrite_bytes(P)
        for i in range(12):
            await asyncio.sleep(1)
            r = await ev(ws, 10 + i, CHECK)
            print(f"   t+{i+1}s:", json.dumps(r))
            if r.get("marker") is None:
                print(">>> RED: page reloaded after dist/index.js rewrite")
                print("[3] re-mark + control: rewrite dist/index.cjs (NOT in renderer graph)")
                print("    baseline:", json.dumps(await ev(ws, 30, MARK)))
                rewrite_bytes(P_CJS)
                gone = False
                for j in range(8):
                    await asyncio.sleep(1)
                    r2 = await ev(ws, 40 + j, CHECK)
                    if r2.get("marker") is None:
                        gone = True
                        print(f"   t+{j+1}s marker gone (unexpected)")
                        break
                print(">>> CONTROL", "FAILED (cjs also reloads)" if gone else "GREEN (cjs rewrite did NOT reload)")
                return
        print(">>> NEGATIVE: index.js rewrite did not reload page within 12s")


asyncio.run(main())
