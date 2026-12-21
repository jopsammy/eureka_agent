# -*- coding: utf-8 -*-
"""批6 第四轮：返回主会话收尾。"""
import asyncio
import json
import urllib.request

import websockets

CDP = "http://127.0.0.1:9333"

BACK2 = r"""
(() => {
  try {
    const all = [...document.querySelectorAll('button,[role="button"],span,div,a')];
    const hits = all.filter(el => {
      const r = el.getBoundingClientRect();
      return r.width > 0 && r.height > 0 && ((el.textContent || '') + (el.title || '')).includes('返回主会话');
    });
    if (!hits.length) return 'NO_HIT';
    const target = hits.sort((a, b) => (a.textContent || '').length - (b.textContent || '').length)[0];
    target.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }));
    target.dispatchEvent(new MouseEvent('mouseup', { bubbles: true }));
    target.dispatchEvent(new MouseEvent('click', { bubbles: true }));
    return 'CLICKED|' + target.tagName + '|' + String(target.className).slice(0, 26);
  } catch (e) {
    return 'ERR|' + e.message;
  }
})()"""

VIEW = r"""
(() => {
  const dlgBtn = [...document.querySelectorAll('button')].some(b => (b.textContent || '').includes('在委派区查看'));
  const ta = !!document.querySelector('textarea');
  const heads = [...document.querySelectorAll('h1,h2,h3')].map(x => (x.textContent || '').trim().slice(0, 20)).filter(Boolean).slice(0, 4);
  const back = [...document.querySelectorAll('button,[role="button"]')].some(el => ((el.textContent || '') + (el.title || '')).includes('返回主会话'));
  return JSON.stringify({ dlgBtn, ta, heads, backAlive: back });
})"""


async def call(ws, expr):
    await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "returnByValue": True}}))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == 1:
            v = msg.get("result", {}).get("result", {}).get("value")
            return json.dumps(v, ensure_ascii=False) if isinstance(v, dict) else v


async def main() -> int:
    targets = json.loads(urllib.request.urlopen(CDP + "/json", timeout=3).read().decode("utf-8"))
    page = next(t for t in targets if t.get("type") == "page")
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=16 * 1024 * 1024) as ws:
        print("before:", await call(ws, VIEW))
        print("click :", await call(ws, BACK2))
        await asyncio.sleep(3)
        print("after :", await call(ws, VIEW))
    return 0


if __name__ == "__main__":
    asyncio.run(main())
