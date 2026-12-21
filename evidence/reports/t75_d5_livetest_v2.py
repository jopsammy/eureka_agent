# -*- coding: utf-8 -*-
"""T7.5/D5 活测 v2：稳定态下纯向上滚轮的物理滚动判定（不 reload，避免锚底竞态干扰）。

判定：
- hit-test：滚轮落点应命中 #messages 内部；
- 向上滚轮（deltaY<0）→ 正值域 st 单调减小（物理滚动有效——对照修复前活测
  「scrollTop 恒 0.5 不动」）；
- 若该会话 hasMore（displayMessages < 总量）→ msgHeads 增长（分页加载可达）。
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
  const r = c.getBoundingClientRect();
  const cx = Math.round(r.x + r.width/2), cy = Math.round(r.y + r.height/2);
  const hit = document.elementFromPoint(cx, cy);
  const hitInMessages = !!(hit && c.contains(hit));
  return JSON.stringify({
    st: Math.round(c.scrollTop), sh: Math.round(c.scrollHeight), ch: c.clientHeight,
    flex: cs.flexDirection, msgHeads, cx, cy, hitInMessages,
    hitTag: hit ? (hit.tagName + '.' + String(hit.className).slice(0, 40)) : null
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
        before = json.loads(await _raw(ws, 1, CHECK))
        print("before:", json.dumps(before, ensure_ascii=False))
        if before.get("err"):
            print("SKIP: 无 #messages")
            return
        if not before.get("hitInMessages"):
            print("WARN: 滚轮落点不在 #messages 内（hit=%s）——滚轮将被其他层吃掉" % before.get("hitTag"))

        results = [before]
        for i in range(6):
            await ws.send(json.dumps({
                "id": 100 + i, "method": "Input.dispatchMouseEvent",
                "params": {"type": "mouseWheel", "x": before["cx"], "y": before["cy"],
                           "deltaX": 0, "deltaY": -500}}))
            await asyncio.sleep(0.8)
            try:
                while True:
                    await asyncio.wait_for(ws.recv(), timeout=0.2)
            except Exception:
                pass
            snap = json.loads(await _raw(ws, 300 + i, CHECK))
            print(f"wheel-up-{i+1}:", json.dumps(snap, ensure_ascii=False))
            results.append(snap)

        st_series = [r.get("st") for r in results]
        mh_series = [r.get("msgHeads") for r in results]
        flex_ok = results[-1].get("flex") == "column"
        scroll_works = any(s < st_series[0] - 5 for s in st_series[1:]) or (st_series[0] == 0 and any(
            s > st_series[0] + 5 for s in st_series[1:]))
        grew = mh_series[-1] > mh_series[0]
        print("VERDICT:", json.dumps({
            "flex_column": flex_ok,
            "hitInMessages": before.get("hitInMessages"),
            "scrollTop_responds_to_wheel": scroll_works,
            "msgHeads_grew": grew,
            "st_series": st_series, "mh_series": mh_series
        }, ensure_ascii=False))


asyncio.run(main())
