# -*- coding: utf-8 -*-
"""批6 第五轮：返回主会话 + 视图断言（防御式）。"""
import asyncio
import json
import urllib.request

import websockets

CDP = "http://127.0.0.1:9333"

VIEW = r"""
(() => {
  try {
    const dlgBtn = Array.from(document.querySelectorAll('button')).some(function (b) { return (b.textContent || '').indexOf('在委派区查看') >= 0; });
    const ta = document.querySelector('textarea') !== null;
    const backAlive = Array.from(document.querySelectorAll('button')).some(function (b) { return ((b.textContent || '') + (b.title || '')).indexOf('返回主会话') >= 0; });
    const heads = Array.from(document.querySelectorAll('h1,h2,h3')).map(function (x) { return (x.textContent || '').trim().slice(0, 20); }).filter(Boolean).slice(0, 4);
    return 'R=' + JSON.stringify({ dlgBtn: dlgBtn, ta: ta, backAlive: backAlive, heads: heads });
  } catch (e) {
    return 'ERR=' + e.message;
  }
})()"""

BACK = r"""
(() => {
  try {
    const hits = Array.from(document.querySelectorAll('button')).filter(function (b) {
      const r = b.getBoundingClientRect();
      return r.width > 0 && ((b.textContent || '') + (b.title || '')).indexOf('返回主会话') >= 0;
    });
    if (!hits.length) return 'NO_HIT';
    const t = hits[0];
    t.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }));
    t.dispatchEvent(new MouseEvent('mouseup', { bubbles: true }));
    t.dispatchEvent(new MouseEvent('click', { bubbles: true }));
    return 'CLICKED=' + (t.textContent || '').trim();
  } catch (e) {
    return 'ERR=' + e.message;
  }
})"""


async def call(ws, expr):
    await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "returnByValue": True}}))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == 1:
            r = msg.get("result", {})
            if "exceptionDetails" in r:
                return "EXC:" + json.dumps(r.get("exceptionDetails", {}).get("exception", {}), ensure_ascii=False)[:120]
            v = r.get("result", {}).get("value")
            return "None" if v is None else str(v)


async def main() -> int:
    targets = json.loads(urllib.request.urlopen(CDP + "/json", timeout=3).read().decode("utf-8"))
    page = next(t for t in targets if t.get("type") == "page")
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=16 * 1024 * 1024) as ws:
        print("before:", await call(ws, VIEW))
        print("click :", await call(ws, BACK))
        await asyncio.sleep(3)
        print("after :", await call(ws, VIEW))
    return 0


if __name__ == "__main__":
    asyncio.run(main())
