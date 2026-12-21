# -*- coding: utf-8 -*-
"""D-B5-1 探针19：滚轮坐标命中元素链 + 各层容器滚动属性。"""
import asyncio
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")

import websockets  # noqa: E402

from test_reports.f13_b4_lib import cdp_page  # noqa: E402

PROBE = r"""
(() => {
  const x = 574, y = 264;
  const chain = [];
  let el = document.elementFromPoint(x, y);
  let hop = 0;
  while (el && hop < 14) {
    const cs = getComputedStyle(el);
    chain.push({ tag: el.tagName, cls: String(el.className).slice(0,44),
      oy: cs.overflowY, st: el.scrollTop, sh: el.scrollHeight, ch: el.clientHeight });
    el = el.parentElement; hop++;
  }
  return JSON.stringify(chain);
})()"""


async def main():
    page = cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": PROBE, "returnByValue": True}}))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == 1:
                print(msg["result"]["result"]["value"])
                return

asyncio.run(main())
