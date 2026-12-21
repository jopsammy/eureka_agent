# -*- coding: utf-8 -*-
"""OOM 排查 v2（2026-09-14）：渲染进程 CPU 采样——直接定位「谁在持续跑」

用途：实测 renderer 在无风暴情况下仍以 ~17MB/s 持续膨胀（V8 heap 仅 +1.6MB/s），
且 DOM 节点 +7/s、事件监听器 +57/s、renderer CPU ~29%。本探针用 CDP CPU profiler
取 10s 采样，按「自身耗时」聚合函数+文件，直接指出分配热点所在的 JS 调用路径。

用法：python cdp_cpu_probe.py [秒数]
输出：cpu_<ts>.json + 控制台 Top 聚合
"""
import asyncio
import json
import os
import sys
import time
import urllib.request

import websockets

CDP = "http://127.0.0.1:9222"
OUT_DIR = os.path.dirname(os.path.abspath(__file__))


def pick_page():
    raw = urllib.request.urlopen(CDP + "/json/list", timeout=5).read()
    for t in json.loads(raw):
        if t.get("type") == "page" and t.get("title") == "Cherry Studio":
            return t["webSocketDebuggerUrl"]
    return None


async def main():
    dur = float(sys.argv[1]) if len(sys.argv) > 1 else 10.0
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

        await call("Profiler.enable")
        await call("Profiler.setSamplingInterval", {"interval": 200})
        await call("Profiler.start")
        print(f"[cpu] sampling {dur}s ...")
        await asyncio.sleep(dur)
        r = await call("Profiler.stop")
        profile = ((r.get("result") or {}).get("profile")) or {}

        out = os.path.join(OUT_DIR, f"cpu_{time.strftime('%H%M%S')}.json")
        with open(out, "w", encoding="utf-8") as f:
            json.dump(profile, f, ensure_ascii=False)

        nodes = {nd["id"]: nd for nd in profile.get("nodes", [])}
        parent = {}
        for nd in profile.get("nodes", []):
            for c in nd.get("children", []) or []:
                parent[c] = nd["id"]

        def label(nd):
            cf = nd.get("callFrame") or {}
            fn = cf.get("functionName") or "(anon)"
            url = (cf.get("url") or "").split("/")[-1]
            return f"{fn} @ {url}:{cf.get('lineNumber')}"

        def root_path(nid, depth=6):
            """从根往下取前 depth 帧——用于识别「是谁在驱动这段热路径」。"""
            chain = []
            cur = nid
            while cur is not None and len(chain) < 64:
                chain.append(cur)
                cur = parent.get(cur)
            chain.reverse()
            return " > ".join(label(nodes[i]) for i in chain[:depth] if i in nodes)

        self_time = {}
        root_time = {}
        noise = ("(idle)", "(program)", "(garbage collector)", "(root)", "(anon) @ :-1")
        for s in profile.get("samples", []):
            key = label(nodes[s]) if s in nodes else "?"
            self_time[key] = self_time.get(key, 0) + 1
            rp = root_path(s)
            if not any(n in rp for n in ("(idle)", "(program)")):
                root_time[rp] = root_time.get(rp, 0) + 1
        total = max(1, len(profile.get("samples", [])))
        busy = max(1, total - self_time.get("(idle) @ :-1", 0) - self_time.get("(program) @ :-1", 0))
        print(f"=== CPU self-time top 20 (samples={total} busy={busy}) ===")
        for k, v in sorted(self_time.items(), key=lambda kv: -kv[1])[:20]:
            if k in noise:
                continue
            print(f"  {v*100.0/busy:5.1f}%busy  {k}")
        print(f"=== 调用栈根路径 top 15（谁在驱动，busy 占比）===")
        for k, v in sorted(root_time.items(), key=lambda kv: -kv[1])[:15]:
            print(f"  {v*100.0/busy:5.1f}%busy  {k}")
        print(f"written: {out}")


if __name__ == "__main__":
    asyncio.run(main())
