# -*- coding: utf-8 -*-
"""OOM 排查 v2（2026-09-14）：通用 CDP 求值小工具。

用法：python cdp_eval2.py "<js 表达式>"
"""
import asyncio
import json
import sys
import urllib.request

import websockets

CDP = "http://127.0.0.1:9222"


def pick_page():
    raw = urllib.request.urlopen(CDP + "/json/list", timeout=5).read()
    for t in json.loads(raw):
        if t.get("type") == "page" and t.get("title") == "Cherry Studio":
            return t["webSocketDebuggerUrl"]
    return None


async def main():
    expr = sys.argv[1]
    if expr.startswith("@"):
        with open(expr[1:], "r", encoding="utf-8") as f:
            expr = f.read()
    ws_url = pick_page()
    if not ws_url:
        print("no page target")
        return
    async with websockets.connect(ws_url, max_size=None, ping_interval=20) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": expr, "returnByValue": True, "awaitPromise": True}}))
        while True:
            r = json.loads(await ws.recv())
            if r.get("id") == 1:
                print(json.dumps(r.get("result") or r, ensure_ascii=False)[:4000])
                return


if __name__ == "__main__":
    asyncio.run(main())
