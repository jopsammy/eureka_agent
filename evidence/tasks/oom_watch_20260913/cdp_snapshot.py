# -*- coding: utf-8 -*-
"""OOM 排查：CDP 一次性内存快照（2026-09-13）

用途：对渲染进程取 V8 heap 明细 + DOM 计数器 + 分配采样（Memory.getAllTimeSamplingProfile），
后者按调用栈聚合分配量，可直接指向「哪里分配了内存」——用于定位「JS heap 低但进程内存高」
的非 JS 内存来源。

变更文档：.trae/documents/20260913_模块0_渲染进程OOM排查与插桩.md
用法：python cdp_snapshot.py
"""
import asyncio
import json
import os
import sys
import urllib.request

import websockets

CDP = "http://127.0.0.1:9333"  # 2026-09-20 起 9222→9333（9222 落 Windows TCP 保留段静默绑定失败，见 STARTUP.md §七）
OUT_DIR = os.path.dirname(os.path.abspath(__file__))


def pick_page():
    raw = urllib.request.urlopen(CDP + "/json/list", timeout=5).read()
    targets = json.loads(raw)
    for t in targets:
        if t.get("type") == "page" and t.get("title") == "Cherry Studio":
            return t["webSocketDebuggerUrl"]
    for t in targets:
        if t.get("type") == "page":
            return t["webSocketDebuggerUrl"]
    return None


async def main():
    ws_url = pick_page()
    if not ws_url:
        print("no page target")
        return
    async with websockets.connect(ws_url, max_size=None) as ws:
        counter = 0
        pending = {}

        async def call(method, params=None):
            nonlocal counter
            counter += 1
            mid = counter
            await ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
            while True:
                m = json.loads(await ws.recv())
                if m.get("id") == mid:
                    return m

        out = {}

        r = await call("Runtime.getHeapUsage")
        out["heapUsage"] = r.get("result")
        print("=== Runtime.getHeapUsage ===")
        print(json.dumps(out["heapUsage"], indent=2))

        r = await call("Memory.getDOMCounters")
        out["domCounters"] = r.get("result")
        print("=== Memory.getDOMCounters ===")
        print(json.dumps(out["domCounters"], indent=2))

        r = await call("Memory.getAllTimeSamplingProfile")
        prof = (r.get("result") or {}).get("profile") or {}
        samples = prof.get("samples") or []
        print(f"=== Memory.getAllTimeSamplingProfile: {len(samples)} samples, total={prof.get('total')} ===")
        agg = {}
        for s in samples:
            stack = s.get("stack") or []
            size = s.get("size", 0)
            if not stack:
                key = "(no stack)"
            else:
                top = stack[0]
                key = f"{top.get('name')} @ {top.get('url', '')}:{top.get('line', 0)}"
            agg[key] = agg.get(key, 0) + size
        top = sorted(agg.items(), key=lambda kv: kv[1], reverse=True)[:25]
        for k, v in top:
            print(f"  {v/1048576.0:10.2f} MB  {k}")
        out["topAllocations"] = [{"key": k, "bytes": v} for k, v in top]

        path = os.path.join(OUT_DIR, "cdp_snapshot.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=2)
        print(f"[snapshot] written: {path}")


if __name__ == "__main__":
    asyncio.run(main())
