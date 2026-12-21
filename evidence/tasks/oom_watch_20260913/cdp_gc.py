# -*- coding: utf-8 -*-
"""OOM 排查：CDP 强制 GC 探测（2026-09-13）

用途：对渲染进程调 HeapProfiler.collectGarbage，比对 GC 前后的 JS heap 与进程内存——
用于区分「垃圾未回收」与「真泄漏/非 JS 内存占用」。

变更文档：.trae/documents/20260913_模块0_渲染进程OOM排查与插桩.md
用法：python cdp_gc.py
"""
import asyncio
import json
import time
import urllib.request

import websockets

CDP = "http://127.0.0.1:9222"


def pick_page():
    raw = urllib.request.urlopen(CDP + "/json/list", timeout=5).read()
    targets = json.loads(raw)
    for t in targets:
        if t.get("type") == "page" and t.get("title") == "Cherry Studio":
            return t["webSocketDebuggerUrl"]
    return None


async def main():
    ws_url = pick_page()
    if not ws_url:
        print("no page target")
        return
    async with websockets.connect(ws_url, max_size=None) as ws:
        counter = 0

        async def call(method, params=None):
            nonlocal counter
            counter += 1
            mid = counter
            await ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
            while True:
                r = json.loads(await ws.recv())
                if r.get("id") == mid:
                    return r

        before = (await call("Runtime.getHeapUsage")).get("result")
        print("heap before GC :", json.dumps(before))
        await call("HeapProfiler.collectGarbage")
        time.sleep(3)
        after = (await call("Runtime.getHeapUsage")).get("result")
        print("heap after  GC :", json.dumps(after))
        dom = (await call("Memory.getDOMCounters")).get("result")
        print("dom counters   :", json.dumps(dom))


if __name__ == "__main__":
    asyncio.run(main())
