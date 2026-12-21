# -*- coding: utf-8 -*-
"""T9-J/J.1 DOM 复核探针2：目标发现 + 页面形态勘察。"""
import asyncio
import json

import requests
import websockets

CDP = "http://localhost:9333"


def list_targets():
    return requests.get(f"{CDP}/json/list", timeout=5).json()


async def main():
    ts = list_targets()
    print("[targets]")
    for t in ts:
        print(" ", t.get("type"), t.get("title", "")[:40], t.get("url", "")[:80])

    pages = [t for t in ts if t.get("type") == "page" and "5173" in t.get("url", "")]
    if not pages:
        print("no 5173 page")
        return
    ws_url = pages[0]["webSocketDebuggerUrl"]

    async with websockets.connect(ws_url, max_size=50 * 1024 * 1024) as ws:
        mid = 0

        async def call(method, params=None, timeout=60):
            nonlocal mid
            mid += 1
            await ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
            while True:
                msg = json.loads(await asyncio.wait_for(ws.recv(), timeout))
                if msg.get("id") == mid:
                    if "error" in msg:
                        raise RuntimeError(str(msg["error"]))
                    return msg.get("result", {})

        async def ev(expr):
            res = await call("Runtime.evaluate", {"expression": expr, "awaitPromise": True, "returnByValue": True})
            if res.get("exceptionDetails"):
                raise RuntimeError(json.dumps(res.get("exceptionDetails"), ensure_ascii=False)[:400])
            return res.get("result", {}).get("value")

        r = await ev(
            "(() => ({ hash: location.hash, title: document.title,"
            " bodyLen: document.body ? document.body.textContent.length : -1,"
            " bodyHead: document.body ? document.body.textContent.trim().slice(0, 300) : '',"
            " divCount: document.querySelectorAll('div').length,"
            " antBtn: document.querySelectorAll('button').length }))()"
        )
        print("[page form]", json.dumps(r, ensure_ascii=False, indent=1))


asyncio.run(main())
