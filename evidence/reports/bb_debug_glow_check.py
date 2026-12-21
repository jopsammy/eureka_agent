import asyncio
import json
import urllib.request

import websockets


async def main() -> None:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    expr = r"""
(() => {
  const bu = document.querySelector('[data-blackbox="bringup"]');
  const glow = bu ? [...bu.querySelectorAll('div')].find(d => (d.style.animation || '').includes('bb-glow')) : null;
  const noise = bu ? [...bu.querySelectorAll('div')].find(d => d.style.backgroundImage && (d.style.backgroundImage || '').includes('svg')) : null;
  const s = document.querySelector('style');
  return JSON.stringify({
    bringup: !!bu,
    glow: glow ? { w: glow.style.width, anim: glow.style.animation, bg: glow.style.background?.slice(0, 60) } : null,
    noise: noise ? { blend: noise.style.mixBlendMode, op: noise.style.opacity, anim: noise.style.animation } : null,
    styleHasGlow: s ? s.textContent.includes('bb-glow') : false,
    styleHasLamp: s ? s.textContent.includes('bb-lamp') : false
  });
})()
"""
    async with websockets.connect(page["webSocketDebuggerUrl"]) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": expr, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 1:
                print(m["result"]["result"]["value"])
                break


asyncio.run(main())
