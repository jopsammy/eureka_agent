# -*- coding: utf-8 -*-
"""D-B5-1 探针25（终判）：真实值变化的滚动链——scroll 事件 → InfiniteScroll → loadMore → msgHeads 增长。"""
import asyncio
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")

import websockets  # noqa: E402

from test_reports.f13_b4_lib import cdp_page  # noqa: E402

SETUP = r"""
(() => {
  const c = document.getElementById('messages');
  window.__d51_scrolls = [];
  if (!c.__d51_hooked2) {
    c.__d51_hooked2 = true;
    c.addEventListener('scroll', () => {
      window.__d51_scrolls.push({ st: c.scrollTop, t: Date.now() });
    }, { passive: true });
  }
  c.scrollTo({ top: 0 });  // 回到最新端
  return 'AT_TOP:' + c.scrollTop;
})()"""

DOSCROLL = r"""
(() => {
  const c = document.getElementById('messages');
  c.scrollTo({ top: c.scrollHeight * -2 });  // 向最旧端
  return 'SCROLLED:' + c.scrollTop;
})()"""

DUMP = r"""
(() => {
  const h = window.__d51_scrolls || []; window.__d51_scrolls = [];
  const c = document.getElementById('messages');
  const govDeleg = [...document.querySelectorAll('.gov-block--delegated-block')].filter(e => e.getBoundingClientRect().height > 5);
  const msgHeads = [...document.querySelectorAll('[class*="message-header"]')].length;
  const dlg = [...document.querySelectorAll('button')].filter(b => (b.textContent||'').includes('在委派区查看')).length;
  return JSON.stringify({ ev: h.slice(-4), st: c.scrollTop, sh: c.scrollHeight, govDelegBlocks: govDeleg.length, dlg, msgHeads });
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

        print(await ev(1, SETUP))
        await asyncio.sleep(0.6)
        for i in range(5):
            print('do:', await ev(10+i, DOSCROLL))
            await asyncio.sleep(1.6)
            print(f'  dump:', await ev(100+i, DUMP))

asyncio.run(main())
