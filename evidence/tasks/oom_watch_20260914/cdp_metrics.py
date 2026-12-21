# -*- coding: utf-8 -*-
"""OOM 排查 v2（2026-09-14）：渲染进程原生堆观测量勘察

用途：确认 CDP 能提供哪些「非 V8」内存观测量——重点是 PartitionAlloc / BlinkGC
等原生堆计数器与原生分配采样（带栈）。上一轮的缺口是「只能看到 V8 heap + DOM，
看不到 GB 级原生内存的归属」，本脚本用于确认能否补上这个观测面。

用法：python cdp_metrics.py [metrics|native|all]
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
            return t["webSocketDebuggerUrl"], t.get("id"), t.get("url")
    for t in json.loads(raw):
        if t.get("type") == "page":
            return t["webSocketDebuggerUrl"], t.get("id"), t.get("url")
    return None, None, None


async def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    ws_url, tid, url = pick_page()
    if not ws_url:
        print("no page target")
        return
    print(f"target id={tid} url={url}")
    async with websockets.connect(ws_url, max_size=None, ping_interval=20) as ws:
        n = 0

        async def call(method, params=None):
            nonlocal n
            n += 1
            mid = n
            await ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
            while True:
                r = json.loads(await ws.recv())
                if r.get("id") == mid:
                    return r

        if mode in ("metrics", "all"):
            await call("Performance.enable")
            r = await call("Performance.getMetrics")
            metrics = ((r.get("result") or {}).get("metrics")) or []
            print(f"=== Performance.getMetrics: {len(metrics)} 项 ===")
            for m in sorted(metrics, key=lambda x: -abs(float(x.get("value", 0)))):
                print(f"  {m['name']:<46} {m['value']}")

        if mode in ("native", "all"):
            r = await call("Memory.getAllTimeSamplingProfile")
            print("=== Memory.getAllTimeSamplingProfile ===")
            print(json.dumps(r, ensure_ascii=False)[:2000])
            r = await call("Memory.getBrowserSamplingProfile")
            print("=== Memory.getBrowserSamplingProfile ===")
            print(json.dumps(r, ensure_ascii=False)[:800])
            r = await call("Memory.getDOMCounters")
            print("=== Memory.getDOMCounters ===")
            print(json.dumps(r, ensure_ascii=False))
            r = await call("Runtime.getHeapUsage")
            print("=== Runtime.getHeapUsage ===")
            print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
