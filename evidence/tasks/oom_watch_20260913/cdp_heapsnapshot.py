# -*- coding: utf-8 -*-
"""OOM 排查：堆快照采集 + 关键计数（2026-09-13）

用途：对渲染进程取 V8 heap snapshot，并统计「Detached 节点 / 对象类型」关键计数——
用于回答「谁持有泄漏对象」（retainer 链即 defect_stack 的直接来源）。
注意：进程内存膨胀主要在非 JS 区，但 detached DOM 的 JS 包装对象仍在 V8 heap 中，
其数量与 retainer 足以定位泄漏组件。

变更文档：.trae/documents/20260913_模块0_渲染进程OOM排查与插桩.md
用法：python cdp_heapsnapshot.py
"""
import asyncio
import json
import os
import time
import urllib.request

import websockets

CDP = "http://127.0.0.1:9222"
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
SNAP_PATH = os.path.join(OUT_DIR, "heap_snapshot.heapsnapshot")


def pick_page():
    raw = urllib.request.urlopen(CDP + "/json/list", timeout=5).read()
    for t in json.loads(raw):
        if t.get("type") == "page" and t.get("title") == "Cherry Studio":
            return t["webSocketDebuggerUrl"]
    return None


async def main():
    ws_url = pick_page()
    if not ws_url:
        print("no page target")
        return
    async with websockets.connect(ws_url, max_size=None, ping_interval=None) as ws:
        counter = 0
        chunks = []
        target_id = None

        async def send(method, params=None):
            nonlocal counter, target_id
            counter += 1
            target_id = counter
            await ws.send(json.dumps({"id": target_id, "method": method, "params": params or {}}))
            return target_id

        await send("HeapProfiler.enable")
        while True:
            r = json.loads(await ws.recv())
            if r.get("id") == target_id:
                break

        print("[snapshot] 采集中 ...")
        t0 = time.time()
        await send("HeapProfiler.takeHeapSnapshot", {"reportProgress": False, "captureNumericValue": False})

        while True:
            r = json.loads(await ws.recv())
            if r.get("method") == "HeapProfiler.addHeapSnapshotChunk":
                chunks.append(r["params"]["chunk"])
            if r.get("id") == target_id:
                break

        data = "".join(chunks)
        with open(SNAP_PATH, "w", encoding="utf-8") as f:
            f.write(data)
        print(f"[snapshot] 完成 {time.time()-t0:.1f}s, {len(data)/1048576:.1f}MB -> {SNAP_PATH}")

        # 轻量统计（流式，避免完整解析）
        snap = json.loads(data)
        meta = snap.get("snapshot", {}).get("meta", {})
        node_types = meta.get("node_types", [])
        node_fields = meta.get("node_fields", [])
        nodes = snap.get("nodes", [])
        n_fields = len(node_fields) if node_fields else 1
        type_idx = node_fields.index("type") if "type" in node_fields else 0
        name_idx = node_fields.index("name") if "name" in node_fields else 1
        strings = snap.get("strings", [])
        counts = {}
        for i in range(0, len(nodes), n_fields):
            t = nodes[i + type_idx]
            label = node_types[t] if isinstance(t, int) and t < len(node_types) else str(t)
            if label == "object":
                ni = nodes[i + name_idx]
                nm = strings[ni] if isinstance(ni, int) and ni < len(strings) else str(ni)
                label = f"object:{nm}"
            counts[label] = counts.get(label, 0) + 1
        top = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)[:30]
        print("=== 对象计数 TOP ===")
        for k, v in top:
            print(f"  {v:>9}  {k}")
        detached = {k: v for k, v in counts.items() if "Detached" in str(k) or "detached" in str(k)}
        print("=== Detached 相关 ===")
        for k, v in sorted(detached.items(), key=lambda kv: kv[1], reverse=True)[:20]:
            print(f"  {v:>9}  {k}")
        with open(os.path.join(OUT_DIR, "heap_counts.json"), "w", encoding="utf-8") as f:
            json.dump({"top": top, "detached": detached}, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    asyncio.run(main())
