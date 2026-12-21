# -*- coding: utf-8 -*-
"""T7.5/D5 活测：修复后 Electron dev 环境滚轮向上回看历史（分页加载可达性）。

判据（对齐 B5 判据修正口径）：
- 修后 #messages computed flex-direction 应为 column（正向容器，正值域）；
- 真滚轮向上（CDP Input.dispatchMouseEvent）→ scrollTop 变化 + 消息头计数增长
 （displayMessages 增长 = 三重死锁解除的行为级证据）；
- 对照锚：修复前活测（evidence/B5/d_b5_1_fix/attribution.json）滚轮 scrollTop 恒 0.5。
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
  const cs = getComputedStyle(c);
  const msgHeads = [...document.querySelectorAll('[class*="message-header"]')].length;
  return JSON.stringify({
    st: Math.round(c.scrollTop), sh: Math.round(c.scrollHeight), ch: c.clientHeight,
    flex: cs.flexDirection, overflowY: cs.overflowY, msgHeads,
    href: location.hash || location.pathname
  });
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
        pre = json.loads(await _raw(ws, 1, CHECK))
        print("pre-reload:", json.dumps(pre, ensure_ascii=False))
        if pre.get("err"):
            print("SKIP: 当前视图无 #messages（非会话视图）")
            return

        # reload 确保修复版挂载（vite HMR 保险）
        await ws.send(json.dumps({"id": 10, "method": "Page.reload"}))
        await asyncio.sleep(8)

        before = json.loads(await _raw(ws, 2, CHECK))
        print("after-reload(before-wheel):", json.dumps(before, ensure_ascii=False))
        if before.get("err"):
            print("FAIL: reload 后无 #messages")
            return

        pos = json.loads(await _raw(ws, 3, r"""
          (() => { const c = document.getElementById('messages'); const r = c.getBoundingClientRect();
            return JSON.stringify({x: Math.round(r.x + r.width/2), y: Math.round(r.y + r.height/2)}); })()"""))
        print("wheel at", pos)

        results = [before]
        for i in range(6):
            await ws.send(json.dumps({
                "id": 100 + i, "method": "Input.dispatchMouseEvent",
                "params": {"type": "mouseWheel", "x": pos["x"], "y": pos["y"],
                           "deltaX": 0, "deltaY": -600}}))
            await asyncio.sleep(0.9)
            try:
                while True:
                    await asyncio.wait_for(ws.recv(), timeout=0.2)
            except Exception:
                pass
            snap = json.loads(await _raw(ws, 300 + i, CHECK))
            print(f"wheel-{i+1}:", json.dumps(snap, ensure_ascii=False))
            results.append(snap)
            await asyncio.sleep(0.6)

        # 判定
        flex_ok = results[-1].get("flex") == "column"
        grew = results[-1].get("msgHeads", 0) > results[0].get("msgHeads", 0)
        st_moved = any(r.get("st") != results[0].get("st") for r in results)
        print("VERDICT:", json.dumps({
            "flex_column(正向容器)": flex_ok,
            "scrollTop_moved(滚轮有效)": st_moved,
            "msgHeads_grew(分页加载可达)": grew,
            "msgHeads_series": [r.get("msgHeads") for r in results],
            "st_series": [r.get("st") for r in results],
            "sh_series": [r.get("sh") for r in results],
        }, ensure_ascii=False))


asyncio.run(main())
