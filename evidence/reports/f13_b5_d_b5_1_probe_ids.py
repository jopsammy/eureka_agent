# -*- coding: utf-8 -*-
"""D-B5-1 探针24：id=messages 唯一性 + scroll 事件实时监听 + InfiniteScroll 行为联动。"""
import asyncio
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")

import websockets  # noqa: E402

from test_reports.f13_b4_lib import cdp_page  # noqa: E402

SETUP = r"""
(() => {
  const all = [...document.querySelectorAll('#messages')];
  window.__d51_scrolls = [];
  all.forEach((c, i) => {
    c.__d51_idx = i;
    if (!c.__d51_hooked) {
      c.__d51_hooked = true;
      c.addEventListener('scroll', () => {
        window.__d51_scrolls.push({ idx: c.__d51_idx, st: c.scrollTop, t: Date.now() });
      }, { capture: false, passive: true });
    }
  });
  return JSON.stringify({ count: all.length, rects: all.map(c => {
    const r = c.getBoundingClientRect();
    return { i: c.__d51_idx, x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height),
      visible: r.width > 50 && r.height > 50 };
  })});
})()"""

DOSCROLL = r"""
(() => {
  const all = [...document.querySelectorAll('#messages')];
  const vis = all.filter(c => c.getBoundingClientRect().height > 100);
  (vis[0] || all[0]).scrollTo({ top: -2000 });
  return 'scrolled';
})()"""

DUMP = r"""
(() => { const h = window.__d51_scrolls || []; window.__d51_scrolls = [];
  const c = [...document.querySelectorAll('#messages')].map(x => x.scrollTop);
  const msgHeads = [...document.querySelectorAll('[class*="message-header"]')].length;
  return JSON.stringify({ events: h.slice(-5), tops: c, msgHeads }); })()"""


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

        print('setup:', await ev(1, SETUP))
        for i in range(6):
            print('do:', await ev(10+i, DOSCROLL))
            await asyncio.sleep(1.5)
            print(f'  dump:', await ev(100+i, DUMP))

asyncio.run(main())
