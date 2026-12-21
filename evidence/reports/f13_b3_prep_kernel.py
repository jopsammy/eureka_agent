# -*- coding: utf-8 -*-
"""D-3a 复验前置：导航 #/agents 触发核拉起，等待 4096 就绪。"""
import asyncio
import json
import sys
import time
import urllib.request

import websockets

sys.stdout.reconfigure(encoding="utf-8")


def port_up(port):
    import socket
    s = socket.socket()
    s.settimeout(1)
    try:
        s.connect(("127.0.0.1", port))
        return True
    except Exception:
        return False
    finally:
        s.close()


async def main():
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=32 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": "location.hash = '#/agents'", "returnByValue": True}}))
        await asyncio.sleep(3)
        # 点击「Eureka Agent」卡片触发核拉起（STARTUP.md：GUI 点 Eureka Agent → 核自动就绪）
        await ws.send(json.dumps({"id": 2, "method": "Runtime.evaluate", "params": {
            "expression": "(() => { const el = [...document.querySelectorAll('div,span,a')].find(e => (e.innerText||'').trim() === 'Eureka Agent'); if (el) { el.click(); return 'CLICKED'; } return 'NOT_FOUND'; })()",
            "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 2:
                print("agent card click:", m["result"]["result"].get("value"))
                break
        print("waiting kernel 4096 ...")
    deadline = time.time() + 180
    while time.time() < deadline:
        if port_up(4096):
            print("kernel 4096 UP at", time.strftime("%H:%M:%S"))
            # 核 HTTP 就绪再确认
            try:
                urllib.request.urlopen("http://127.0.0.1:4096/session", timeout=5)
                print("kernel /session 200 OK")
                return
            except Exception as e:
                print("kernel http not ready yet:", e)
        time.sleep(3)
    print("TIMEOUT: kernel 4096 not up")


asyncio.run(main())
