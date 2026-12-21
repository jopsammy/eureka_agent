"""debug-blackbox-bringup-noise · Part 2 轮询版：演出期 computed style 采样。

Part 1 已证实贴片为实心图层（v1/v2 亮灰 meanLuma≈186；v3 近黑 meanLuma≈7）。
本脚本实证 H1（noiseOpacity 恒 0）与 H4（演出生命周期时长）：
50ms 轮询抓 [data-blackbox="bringup"]，出现期间连续采样噪声层 computed style。

用法：与 start_dev 并行启动（渲染层加载即演出出现，窗口仅 1-2s）。
"""

import asyncio
import json
import time
import urllib.request

import websockets

SAMPLE = r"""
(() => {
  const bu = document.querySelector('[data-blackbox="bringup"]');
  if (!bu) return null;
  const noiseDiv = bu.querySelector('div[style*="inset"]');
  const cs = noiseDiv ? getComputedStyle(noiseDiv) : null;
  const cardCs = getComputedStyle(bu);
  return JSON.stringify({
    t: Math.round(performance.now()),
    noiseOpacity: cs ? cs.opacity : null,
    noiseBgHead: cs ? String(cs.backgroundImage).slice(0, 40) : null,
    noiseAnim: cs ? cs.animationName : null,
    cardFilter: cardCs.filter,
    cardAnim: cardCs.animationName,
    rows: bu.querySelectorAll('div[style*="gridTemplateColumns"]').length,
    text: bu.textContent.replace(/\s+/g, ' ').slice(0, 120)
  });
})()
"""


async def ev(ws, eid, expr):
    await ws.send(json.dumps({"id": eid, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "returnByValue": True}}))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == eid:
            res = msg["result"]
            if "exceptionDetails" in res:
                return {"__exc": json.dumps(res["exceptionDetails"])[:300]}
            v = res["result"].get("value")
            return json.loads(v) if v is not None else None


async def main() -> None:
    t_start = time.time()
    ws = None
    print("等待 9333 CDP 页面…", flush=True)
    while ws is None:
        try:
            tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json", timeout=2).read())
            pages = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")]
            if pages:
                ws = await websockets.connect(pages[0]["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024)
        except Exception:
            await asyncio.sleep(0.5)
    print("已连接，开始 50ms 轮询演出（最长 180s）…", flush=True)
    eid = 0
    seen_any = False
    while time.time() - t_start < 180:
        eid += 1
        try:
            r = await ev(ws, eid, SAMPLE)
        except Exception:
            break
        if r is not None:
            seen_any = True
            print(json.dumps(r, ensure_ascii=False), flush=True)
        await asyncio.sleep(0.05)
    if not seen_any:
        print("(180s 内未捕获到 bringup 演出)", flush=True)


asyncio.run(main())
