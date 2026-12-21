# -*- coding: utf-8 -*-
"""f9 措辞层 P5d：O-3 可读性基线素材——CDP 截图（面板含 FAILED 判词态 + 链 hover 计数白描态）。"""
import asyncio
import base64
import json
import urllib.request

import websockets

WAIT_CHAIN = "(() => !!document.querySelector('[data-blackbox=\"chain\"]'))()"
CLICK = """(() => {
  const chain = document.querySelector('[data-blackbox="chain"]');
  if (!chain) return 'NO_CHAIN';
  if (document.querySelector('[data-blackbox="panel"]')) return 'ALREADY_OPEN';
  chain.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  return 'CLICKED';
})()"""
HOVER = """(() => {
  const chain = document.querySelector('[data-blackbox="chain"]');
  if (chain) chain.dispatchEvent(new MouseEvent('mouseover', { bubbles: true }));
  return 'HOVERED';
})()"""


async def send(ws, msg):
    await ws.send(json.dumps(msg))


async def recv(ws, id_):
    while True:
        m = json.loads(await ws.recv())
        if m.get("id") == id_:
            return m


async def call(ws, id_, expr):
    await send(ws, {"id": id_, "method": "Runtime.evaluate",
                    "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}})
    m = await recv(ws, id_)
    return m["result"]["result"]["value"]


async def shot(ws, id_, path):
    await send(ws, {"id": id_, "method": "Page.captureScreenshot", "params": {"format": "png"}})
    m = await recv(ws, id_)
    with open(path, 'wb') as f:
        f.write(base64.b64decode(m["result"]["data"]))
    print("saved:", path)


async def main() -> None:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=40 * 1024 * 1024) as ws:
        for _ in range(15):
            if await call(ws, 1, WAIT_CHAIN) == "true":
                break
            await asyncio.sleep(1.5)
        print("click:", await call(ws, 2, CLICK))
        await asyncio.sleep(2.5)
        # 图1：面板全图（含 FAILED 判词 + E 区 + D 区 + C 区事件流中文词眼）
        await shot(ws, 3, r'd:\eureka_agent\test_reports\bb_wording_baseline_panel_20260922.png')
        # 图2：链 hover（计数白描 + 判词 tooltip）
        print(await call(ws, 4, HOVER))
        await asyncio.sleep(1)
        await shot(ws, 5, r'd:\eureka_agent\test_reports\bb_wording_baseline_hover_20260922.png')


asyncio.run(main())
