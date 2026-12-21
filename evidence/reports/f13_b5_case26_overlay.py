# -*- coding: utf-8 -*-
"""案26 归因：截图 + overlay 探测 + 委派区在非遮挡状态下的复采。"""
import base64
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import cdp_page  # noqa: E402
from test_reports.f13_b5_lib import save, cdp_eval_sync  # noqa: E402
import asyncio
import websockets

OVERLAY = r"""
(() => {
  // 高 z-index 全屏层
  const big = [...document.querySelectorAll('div')].filter(d => {
    const s = getComputedStyle(d);
    const r = d.getBoundingClientRect();
    return (parseInt(s.zIndex) > 100 || s.position === 'fixed') && r.width > 400 && r.height > 300;
  }).map(d => ({cls: String(d.className).slice(0, 50), z: getComputedStyle(d).zIndex,
                w: Math.round(d.getBoundingClientRect().width), h: Math.round(d.getBoundingClientRect().height),
                text: (d.textContent || '').slice(0, 80).replace(/\s+/g, ' ')})).slice(0, 6);
  return JSON.stringify({overlays: big, bodyLen: (document.body.innerText || '').length});
})()"""


async def shot():
    page = cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=30 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 9, "method": "Page.captureScreenshot",
                                  "params": {"format": "jpeg", "quality": 55}}))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == 9:
                return msg["result"]["data"]


if __name__ == "__main__":
    ov = cdp_eval_sync(OVERLAY)
    print("OVERLAY =", ov)
    b64 = asyncio.run(shot())
    p = save("case26_f5_deleg_zone/ui_state.jpg", "PLACEHOLDER")
    import os
    with open(os.path.join(os.path.dirname(p), "ui_state.jpg.b64"), "w") as f:
        f.write(b64)
    with open(os.path.join(os.path.dirname(p), "ui_state.jpg"), "wb") as f:
        f.write(base64.b64decode(b64))
    print("shot saved")
