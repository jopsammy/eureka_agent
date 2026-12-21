# -*- coding: utf-8 -*-
"""f13 B6：CDP Input.dispatchMouseEvent 真实点击（antd Tree switcher 展开等）。
用法：python f13_b6_input_click.py <css_selector> [--n 1]
"""
import asyncio
import json
import sys
import urllib.request

import websockets


async def main():
    sel = sys.argv[1]
    n = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[2] == "--n" else 1
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json", timeout=5).read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=1 << 25) as ws:
        async def call(id_, method, params):
            await ws.send(json.dumps({"id": id_, "method": method, "params": params}))
            while True:
                msg = json.loads(await ws.recv())
                if msg.get("id") == id_:
                    return msg.get("result", {})
        # 取第一个匹配元素的中心坐标
        r = await call(1, "Runtime.evaluate", {
            "expression": f"(() => {{ const e = document.querySelector({json.dumps(sel)});"
                          f"if (!e) return JSON.stringify({{ok:false, why:'not_found'}});"
                          f"const r = e.getBoundingClientRect();"
                          f"return JSON.stringify({{ok:true, x: r.left + r.width/2, y: r.top + r.height/2, w: r.width, h: r.height}}); }})()",
            "returnByValue": True})
        info = json.loads(r["result"]["value"])
        print("target:", info)
        if not info.get("ok"):
            return
        for i in range(n):
            await call(10 + i * 4, "Input.dispatchMouseEvent", {
                "type": "mousePressed", "x": info["x"], "y": info["y"], "button": "left", "clickCount": 1})
            await call(11 + i * 4, "Input.dispatchMouseEvent", {
                "type": "mouseReleased", "x": info["x"], "y": info["y"], "button": "left", "clickCount": 1})
            await asyncio.sleep(0.4)
        print(f"clicked x{n}")


if __name__ == "__main__":
    asyncio.run(main())
