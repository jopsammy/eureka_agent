# -*- coding: utf-8 -*-
"""D-B5-1 探针18：CDP Input.dispatchMouseEvent(mouseWheel) 原生滚动 → 分页加载历史消息 → SubagentBlock 渲染断言。"""
import asyncio
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")

import websockets  # noqa: E402

from test_reports.f13_b4_lib import cdp_eval, cdp_page  # noqa: E402

CHECK = r"""
(() => {
  const c = document.getElementById('messages');
  const govDeleg = [...document.querySelectorAll('.gov-block--delegated-block')].filter(e => e.getBoundingClientRect().height > 5);
  const leaf = [...document.querySelectorAll('span,div')].filter(el => el.children.length === 0);
  const writing = leaf.filter(el => /正在被委派/.test(el.textContent||'')).length;
  const done = leaf.filter(el => /治理锚点已写入|委派异常/.test(el.textContent||'')).length;
  const dlg = [...document.querySelectorAll('button')].filter(b => (b.textContent||'').includes('在委派区查看')).length;
  const grp = leaf.filter(el => /委派\s*\(/.test((el.textContent||'').trim())).map(el=>(el.textContent||'').trim().slice(0,34));
  const msgHeads = [...document.querySelectorAll('[class*="message-header"]')].length;
  return JSON.stringify({ st: c ? Math.round(c.scrollTop) : null, sh: c ? Math.round(c.scrollHeight) : null,
    govDelegBlocks: govDeleg.length, writing, done, dlg, grp, msgHeads });
})()"""


async def main():
    page = cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
        # 找 messages 容器中心坐标
        pos = json.loads(await _raw(ws, 1, r"""
          (() => { const c = document.getElementById('messages'); const r = c.getBoundingClientRect();
            return JSON.stringify({x: Math.round(r.x + r.width/2), y: Math.round(r.y + r.height/2)}); })()"""))
        print('wheel at', pos)
        print('before:', await _raw(ws, 2, CHECK))
        for i in range(10):
            await ws.send(json.dumps({
                "id": 100 + i, "method": "Input.dispatchMouseEvent",
                "params": {"type": "mouseWheel", "x": pos['x'], "y": pos['y'],
                           "deltaX": 0, "deltaY": 600}}))
            await asyncio.sleep(0.8)
            # drain
            try:
                while True:
                    await asyncio.wait_for(ws.recv(), timeout=0.2)
            except Exception:
                pass
            print(f'wheel {i+1}:', await _raw(ws, 300 + i, CHECK))
            await asyncio.sleep(0.7)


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

asyncio.run(main())
