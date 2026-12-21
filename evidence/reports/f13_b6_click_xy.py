# -*- coding: utf-8 -*-
"""f13 B6：按坐标 CDP 原生点击（Input.dispatchMouseEvent）。
用法：python f13_b6_click_xy.py <x> <y> [n_clicks] [shift(0/1)]
"""
import asyncio
import json
import sys
import urllib.request

import websockets


async def main():
    x, y = float(sys.argv[1]), float(sys.argv[2])
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    shift = len(sys.argv) > 4 and sys.argv[4] == "1"
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json", timeout=5).read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=1 << 25) as ws:
        async def call(id_, method, params):
            await ws.send(json.dumps({"id": id_, "method": method, "params": params}))
            while True:
                msg = json.loads(await ws.recv())
                if msg.get("id") == id_:
                    return msg.get("result", {})
        for i in range(n):
            mid = 100 + i * 5
            mods = {"shift": 1} if shift else {}
            await call(mid, "Input.dispatchMouseEvent", {
                "type": "mousePressed", "x": x, "y": y, "button": "left", "clickCount": 1, "modifiers": 8 if shift else 0})
            await call(mid + 1, "Input.dispatchMouseEvent", {
                "type": "mouseReleased", "x": x, "y": y, "button": "left", "clickCount": 1, "modifiers": 8 if shift else 0})
            await asyncio.sleep(0.4)
    print(f"clicked ({x},{y}) x{n} shift={shift}")


if __name__ == "__main__":
    asyncio.run(main())
