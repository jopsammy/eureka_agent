# -*- coding: utf-8 -*-
"""D-B5-1 探针23：还原 scrollTop 属性 → 负值滚动 + 分页观测。"""
import asyncio
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")

import websockets  # noqa: E402

from test_reports.f13_b4_lib import cdp_page  # noqa: E402

RESTORE = r"""
(() => {
  const c = document.getElementById('messages');
  delete c.scrollTop;  // 删除实例级 defineProperty，回落原型
  return 'RESTORED:' + c.scrollTop;
})()"""

GO = r"""
(() => {
  const c = document.getElementById('messages');
  c.scrollTo({ top: -2000 });
  return JSON.stringify({ st: c.scrollTop });
})()"""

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
  return JSON.stringify({ st: c.scrollTop, govDelegBlocks: govDeleg.length, writing, done, dlg, grp, msgHeads });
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
                    r = msg["result"]
                    if "exceptionDetails" in r:
                        return 'EXC:' + json.dumps(r["exceptionDetails"])[:120]
                    return r["result"]["value"]

        print(await ev(1, RESTORE))
        for i in range(10):
            print(f'go {i+1}:', await ev(10+i, GO))
            await asyncio.sleep(1.2)
            print(f'  check:', await ev(100+i, CHECK))

asyncio.run(main())
