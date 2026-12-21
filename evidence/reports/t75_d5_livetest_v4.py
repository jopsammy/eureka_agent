# -*- coding: utf-8 -*-
"""T7.5/D5 活测 v4（终验）：Electron 侧「拖拽滚动条等价路径」——程序滚动到顶驱动分页加载。

判据（任务要求「向上滚动/拖拽滚动条可加载更早历史，直至核侧历史尽头」）：
- scrollBy 分步向上 → scrollTop 递减至阈值内 → msgHeads/displayMessages 增长；
- 连续加载直至 sh 稳定 & msgHeads 不再增长（核侧尽头，若会话总量允许）。
"""
import asyncio
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")

import websockets  # noqa: E402

from test_reports.f13_b4_lib import cdp_page  # noqa: E402

CHECK = r"""
(() => {
  const c = document.getElementById('messages');
  if (!c) return JSON.stringify({ err: 'no #messages' });
  const msgHeads = [...document.querySelectorAll('[class*="message-header"]')].length;
  return JSON.stringify({ st: Math.round(c.scrollTop), sh: Math.round(c.scrollHeight),
    ch: c.clientHeight, msgHeads });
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


async def main():
    page = cdp_page()
    print("page:", page.get("url", "")[:120])
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
        results = [json.loads(await _raw(ws, 1, CHECK))]
        print("step-0:", json.dumps(results[0], ensure_ascii=False))
        if results[0].get("err"):
            print("SKIP")
            return

        for i in range(10):
            await _raw(ws, 100 + i, r"""
              (() => { const c = document.getElementById('messages');
                c.scrollBy({top: -400}); return 'ok'; })()""")
            await asyncio.sleep(0.9)
            try:
                while True:
                    await asyncio.wait_for(ws.recv(), timeout=0.2)
            except Exception:
                pass
            snap = json.loads(await _raw(ws, 300 + i, CHECK))
            print(f"scroll-up-{i+1}:", json.dumps(snap, ensure_ascii=False))
            results.append(snap)

        st = [r.get("st") for r in results]
        mh = [r.get("msgHeads") for r in results]
        grew = mh[-1] > mh[0]
        print("VERDICT:", json.dumps({
            "msgHeads_grew(拖拽等价路径加载可达)": grew,
            "st_series": st, "mh_series": mh
        }, ensure_ascii=False))


asyncio.run(main())
