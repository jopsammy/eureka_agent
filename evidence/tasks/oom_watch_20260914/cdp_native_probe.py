# -*- coding: utf-8 -*-
"""OOM 排查 v2（2026-09-14）：渲染进程**原生分配**采样（defect_stack 取证入口）

上一轮的缺口：只能看到 V8 heap（~300MB）与 DOM（~3000 节点），而进程提交量涨到 GB 级，
「谁在分配」无从取证。本脚本经 CDP 的原生分配采样把分配点连同调用栈取下来。

依赖主进程 dev-only 开关 `--enable-heap-profiling=native`
（见 cherry-studio-v1.9/src/main/index.ts L110-117；变更文档 20260914_模块0_OOM消融测量方法修复.md）。

用法：
  python cdp_native_probe.py start            # 开启采样（interval 字节，越小越细）
  python cdp_native_probe.py dump  baseline   # 取全时采样档 -> native_<tag>.json + 打印 top 栈
输出：native_<tag>.json
"""
import asyncio
import json
import os
import sys
import urllib.request

import websockets

CDP = "http://127.0.0.1:9222"
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
SAMPLE_INTERVAL = 65536  # 平均每 64KB 一次采样（CDP 允许 [10000, 1MB]）


def pick_page():
    raw = urllib.request.urlopen(CDP + "/json/list", timeout=5).read()
    for t in json.loads(raw):
        if t.get("type") == "page" and t.get("title") == "Cherry Studio":
            return t["webSocketDebuggerUrl"]
    return None


async def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "dump"
    ws_url = pick_page()
    if not ws_url:
        print("no page target")
        return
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

        if mode == "start":
            r = await call("Memory.startSampling", {"samplingInterval": SAMPLE_INTERVAL})
            print(f"startSampling -> {json.dumps(r, ensure_ascii=False)}")
            return

        # dump
        tag = sys.argv[2] if len(sys.argv) > 2 else "snap"
        r = await call("Memory.getAllTimeSamplingProfile")
        profile = ((r.get("result") or {}).get("profile")) or {}
        samples = profile.get("samples") or []
        out = os.path.join(OUT_DIR, f"native_{tag}.json")
        with open(out, "w", encoding="utf-8") as f:
            json.dump(profile, f, ensure_ascii=False, indent=1)

        agg = {}
        for s in samples:
            stack = s.get("stack") or ["<none>"]
            key = " | ".join(str(x) for x in stack[:6])
            agg[key] = agg.get(key, 0) + int(s.get("size", 0))
        total = sum(int(s.get("size", 0)) for s in samples)
        print(f"=== native profile tag={tag}: samples={len(samples)} total={total/1048576:.1f}MB ===")
        for k, v in sorted(agg.items(), key=lambda kv: -kv[1])[:30]:
            print(f"  {v/1048576:>9.3f} MB  {k}")

        heap = (await call("Runtime.getHeapUsage")).get("result") or {}
        dom = (await call("Memory.getDOMCounters")).get("result") or {}
        print(f"heapUsed={heap.get('usedSize', 0)/1048576:.1f}MB "
              f"embedder={heap.get('embedderHeapUsedSize', 0)/1048576:.1f}MB "
              f"backing={heap.get('backingStorageSize', 0)/1048576:.1f}MB "
              f"dom={dom}")
        print(f"written: {out}")


if __name__ == "__main__":
    asyncio.run(main())
