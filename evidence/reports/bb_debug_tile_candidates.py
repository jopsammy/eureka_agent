"""噪点贴片参数快验：三组 slope/intercept 候选 → canvas 像素统计（brightPct/meanLuma）。"""

import asyncio
import json
import urllib.request

import websockets


def tile(slope: float, intercept: float) -> str:
    f = f"feFuncR type='linear' slope='{slope}' intercept='{intercept}'"
    g = f"feFuncG type='linear' slope='{slope}' intercept='{intercept}'"
    b = f"feFuncB type='linear' slope='{slope}' intercept='{intercept}'"
    return ("url(\"data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' width='120' height='120'>"
            f"<filter id='n'><feTurbulence type='turbulence' baseFrequency='0.85' numOctaves='1' stitchTiles='stitch'/>"
            "<feColorMatrix type='sRGB'/>"
            f"<feComponentTransfer>{f}{g}{b}</feComponentTransfer></filter>"
            "<rect width='120' height='120' filter='url(%23n)'/></svg>\")")


CANDS = {"s3_i1.2": tile(3, -1.2), "s5_i2": tile(5, -2), "s2.5_i1": tile(2.5, -1)}

JS = r"""
(() => Promise.all(Object.entries(window.__T).map(([name, raw]) => new Promise(res => {
  const url = raw.slice(5, -2); const img = new Image();
  img.onload = () => { const c = document.createElement('canvas'); c.width = 64; c.height = 64;
    const x = c.getContext('2d'); x.drawImage(img, 0, 0, 64, 64); const d = x.getImageData(0, 0, 64, 64).data;
    let bright = 0, mid = 0, n = 0, sum = 0;
    for (let i = 0; i < d.length; i += 4) { n++; sum += d[i]; if (d[i] > 128) bright++; if (d[i] > 32) mid++; }
    res({ name, brightPct: Math.round(bright * 1000 / n) / 10, midPct: Math.round(mid * 1000 / n) / 10, meanLuma: Math.round(sum / n * 10) / 10 }); };
  img.onerror = () => res({ name, err: 1 }); img.src = url;
}))).then(r => JSON.stringify(r)))()
"""


async def ev(ws, eid, expr, ap=False):
    await ws.send(json.dumps({"id": eid, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "returnByValue": True, "awaitPromise": ap}}))
    while True:
        m = json.loads(await ws.recv())
        if m.get("id") == eid:
            return json.loads(m["result"]["result"]["value"])


async def main() -> None:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"]) as ws:
        await ev(ws, 1, f"(() => {{ window.__T = {json.dumps(CANDS)}; return '\"1\"' }})()")
        print(json.dumps(await ev(ws, 2, JS, True), ensure_ascii=False, indent=1))


asyncio.run(main())
