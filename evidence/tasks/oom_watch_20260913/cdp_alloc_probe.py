# -*- coding: utf-8 -*-
"""OOM 排查：CDP 分配采样探针（2026-09-13）

用途：对渲染进程启用 Chromium 分配采样（Memory.startSampling），在**受控**的文件风暴
下采集分配热点，并由 Memory.getAllTimeSamplingProfile 输出**分配量最大的调用栈**——
用于补上「11GB 非 JS 内存」的红归因锚（defect_stack：指不到代码行就无法归因）。

变更文档：.trae/documents/20260913_模块0_渲染进程OOM排查与插桩.md
用法：python cdp_alloc_probe.py [文件数，默认 2000]
"""
import asyncio
import json
import os
import sys
import urllib.request

import websockets

CDP = "http://127.0.0.1:9222"
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
STORM_DIR = r"d:\eureka_agent\sandbox\f7_storm_probe"
DEFAULT_FILES = 2000


def pick_page():
    raw = urllib.request.urlopen(CDP + "/json/list", timeout=5).read()
    for t in json.loads(raw):
        if t.get("type") == "page" and t.get("title") == "Cherry Studio":
            return t["webSocketDebuggerUrl"]
    return None


def make_storm(root, n):
    os.makedirs(root, exist_ok=True)
    for i in range(n):
        with open(os.path.join(root, f"s{i}.txt"), "w", encoding="utf-8") as f:
            f.write("x")


def drop_storm(root):
    import shutil
    if os.path.isdir(root):
        shutil.rmtree(root, ignore_errors=True)


def frame_key(stack):
    for f in stack or []:
        if isinstance(f, dict):
            return f"{f.get('name')} @ {f.get('url', '')}:{f.get('line', 0)}"
    return "(no frame)"


async def main():
    n_files = int(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_FILES
    ws_url = pick_page()
    if not ws_url:
        print("no page target")
        return
    async with websockets.connect(ws_url, max_size=None, ping_interval=20) as ws:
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

        print("[1] startSampling ...")
        r = await call("Memory.startSampling")
        print("    ->", json.dumps(r.get("result", r.get("error"))))

        before = (await call("Runtime.getHeapUsage")).get("result") or {}
        print(f"[2] heap before: used={before.get('usedSize', 0)/1048576:.1f}MB "
              f"embedder={before.get('embedderHeapUsedSize', 0)/1048576:.1f}MB "
              f"backing={before.get('backingStorageSize', 0)/1048576:.1f}MB")

        print(f"[3] storm {n_files} files -> {STORM_DIR}")
        drop_storm(STORM_DIR)
        await asyncio.to_thread(make_storm, STORM_DIR, n_files)
        await asyncio.sleep(4)

        after = (await call("Runtime.getHeapUsage")).get("result") or {}
        print(f"[4] heap after : used={after.get('usedSize', 0)/1048576:.1f}MB "
              f"embedder={after.get('embedderHeapUsedSize', 0)/1048576:.1f}MB "
              f"backing={after.get('backingStorageSize', 0)/1048576:.1f}MB")

        print("[5] getAllTimeSamplingProfile ...")
        prof = (await call("Memory.getAllTimeSamplingProfile")).get("result") or {}
        profile = prof.get("profile") or {}
        samples = profile.get("samples") or []
        print(f"    samples={len(samples)} total={profile.get('total')}")

        agg = {}
        for s in samples:
            size = s.get("size", 0)
            key = frame_key(s.get("stack"))
            agg[key] = agg.get(key, 0) + size
        top = sorted(agg.items(), key=lambda kv: kv[1], reverse=True)[:30]
        print("=== TOP allocation sites (bytes) ===")
        for k, v in top:
            print(f"  {v/1048576.0:10.2f} MB  {k}")

        await call("Memory.stopSampling")

        path = os.path.join(OUT_DIR, "cdp_alloc_profile.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"before": before, "after": after, "files": n_files,
                       "topAllocations": [{"key": k, "bytes": v} for k, v in top]}, f,
                      ensure_ascii=False, indent=2)
        print(f"[6] written: {path}")

        drop_storm(STORM_DIR)
        print("[7] storm dir cleaned")


if __name__ == "__main__":
    asyncio.run(main())
