# -*- coding: utf-8 -*-
"""D-B5-1 探针20：column-reverse 方向分辨——deltaY 负值（向上滚）+ 双向探测。"""
import asyncio
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")

import websockets  # noqa: E402

from test_reports.f13_b4_lib import cdp_page  # noqa: E402

CHECK = r"""
(() => {
  const c = document.getElementById('messages');
  const govDeleg = [...document.querySelectorAll('.gov-block--delegated-block')].filter(e => e.getBoundingClientRect().height > 5);
  const leaf = [...document.querySelectorAll('span,div')].filter(el => el.children.length === 0);
  const writing = leaf.filter(el => /正在被委派/.test(el.textContent||'')).length;
  const done = leaf.filter(el => /治理锚点已写入|委派异常/.test(el.textContent||'')).length;
  const dlg = [...document.querySelectorAll('button')].filter(b => (b.textContent||'').includes('在委派区查看')).length;
  const msgHeads = [...document.querySelectorAll('[class*="message-header"]')].length;
  return JSON.stringify({ st: c ? c.scrollTop : null, govDelegBlocks: govDeleg.length, writing, done, dlg, msgHeads });
})()"""


async def main():
    page = cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:

        async def ev(id_, expr):
            await ws.send(json.dumps({"id": id_, "method": "Runtime.evaluate",
                                      "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
            while True:
                msg = json.loads(await ws.recv())
                if msg.get("id") == id_:
                    return msg["result"]["result"]["value"]

        pos = json.loads(await ev(1, '(() => { const c = document.getElementById("messages"); const r = c.getBoundingClientRect(); return JSON.stringify({x: Math.round(r.x+r.width/2), y: Math.round(r.y+r.height/2)}); })()'))
        print('deltaY=-600 (向上):')
        for i in range(8):
            await ws.send(json.dumps({"id": 100+i, "method": "Input.dispatchMouseEvent",
                                      "params": {"type": "mouseWheel", "x": pos['x'], "y": pos['y'], "deltaX": 0, "deltaY": -600}}))
            await asyncio.sleep(0.7)
            try:
                while True:
                    await asyncio.wait_for(ws.recv(), timeout=0.15)
            except Exception:
                pass
            print(f'  {i+1}:', await ev(200+i, CHECK))

asyncio.run(main())
