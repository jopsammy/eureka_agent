# -*- coding: utf-8 -*-
"""T7.5/D5 活测 v3：区分「Electron CDP 合成滚轮器械限制」vs「#messages 特有滚轮缺陷」。

三路对照：
A. Input.dispatchMouseEvent(mouseWheel) 打在 document.body（页面级）——若也不动，
   说明 Electron 对 CDP 合成滚轮全局不驱动滚动（器械限制）；
B. Input.synthesizeScrollGesture（CDP 手势合成，更接近真实滚动链）打 #messages；
C. programmatic scrollBy（参照：容器本身可滚）。
"""
import asyncio
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")

import websockets  # noqa: E402

from test_reports.f13_b4_lib import cdp_page  # noqa: E402

STATE = r"""
(() => {
  const c = document.getElementById('messages');
  const doc = document.scrollingElement || document.documentElement;
  return JSON.stringify({ st: c ? Math.round(c.scrollTop) : null, docSt: Math.round(doc.scrollTop) });
})()"""


async def _raw(ws, id_, expr):
    await ws.send(json.dumps({"id": id_, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == id_:
            res = msg["result"]
            if "exceptionDetails" in res:
                raise RuntimeError(json.dumps(res["exceptionDetails"])[:300])
            return res["result"]["value"]


async def drain(ws):
    try:
        while True:
            await asyncio.wait_for(ws.recv(), timeout=0.3)
    except Exception:
        pass


async def snap(ws, tag, idc):
    s = json.loads(await _raw(ws, idc, STATE))
    print(tag, s)
    return s


async def main():
    page = cdp_page()
    print("page:", page.get("url", "")[:120])
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
        rect = json.loads(await _raw(ws, 1, r"""
          (() => { const c = document.getElementById('messages'); const r = c.getBoundingClientRect();
            return JSON.stringify({x: Math.round(r.x + r.width/2), y: Math.round(r.y + r.height/2)}); })()"""))
        print("rect:", rect)

        # A: mouseWheel 打页面中心（body 层）
        await snap(ws, "A0-before", 10)
        for i in range(2):
            await ws.send(json.dumps({"id": 100 + i, "method": "Input.dispatchMouseEvent",
                "params": {"type": "mouseWheel", "x": 400, "y": 400, "deltaX": 0, "deltaY": -500}}))
            await asyncio.sleep(0.6)
            await drain(ws)
        await snap(ws, "A-after(body-wheel)", 11)

        # B: synthesizeScrollGesture 打 #messages（向上）
        await snap(ws, "B0-before", 20)
        for i in range(2):
            await ws.send(json.dumps({"id": 200 + i, "method": "Input.synthesizeScrollGesture",
                "params": {"x": rect["x"], "y": rect["y"], "xDistance": 0, "yDistance": -300,
                           "speed": 800}}))
            await asyncio.sleep(1.2)
            await drain(ws)
        await snap(ws, "B-after(gesture-up)", 21)

        # C: programmatic scrollBy（参照）
        await _raw(ws, 30, r"""
          (() => { const c = document.getElementById('messages'); c.scrollBy({top: -200}); return 'ok'; })()""")
        await asyncio.sleep(0.4)
        c_after = await snap(ws, "C-after(scrollBy-200)", 31)

        # D: mouseWheel 再打 #messages（gesture 后复查）
        for i in range(2):
            await ws.send(json.dumps({"id": 300 + i, "method": "Input.dispatchMouseEvent",
                "params": {"type": "mouseWheel", "x": rect["x"], "y": rect["y"], "deltaX": 0, "deltaY": -500}}))
            await asyncio.sleep(0.6)
            await drain(ws)
        await snap(ws, "D-after(messages-wheel)", 32)


asyncio.run(main())
