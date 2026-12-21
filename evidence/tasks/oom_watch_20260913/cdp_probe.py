# -*- coding: utf-8 -*-
"""OOM 排查插桩：CDP 采集器（2026-09-13）

用途：连接 Cherry dev 的 CDP（127.0.0.1:9222），周期采样主窗口渲染进程的
V8 heap / DOM 节点数 / JS 事件监听器数，并捕获渲染层 console 与未捕获异常
（补上「渲染层日志不落盘」的既有盲区）。

崩溃时 websocket 断开——断开时刻 + 最后的曲线即为归因证据。

变更文档：.trae/documents/20260913_模块0_渲染进程OOM排查与插桩.md
用法：python cdp_probe.py     （常驻；Ctrl+C 停止）
"""
import asyncio
import json
import os
import time
import urllib.request

import websockets

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
HEAP_CSV = os.path.join(OUT_DIR, "cdp_heap.csv")
CONSOLE_LOG = os.path.join(OUT_DIR, "cdp_console.log")
CDP = "http://127.0.0.1:9222"
INTERVAL_S = 1.0
MB = 1048576.0


def log_line(path, line):
    with open(path, "a", encoding="utf-8", errors="replace") as f:
        f.write(line + "\n")
        f.flush()


def find_main_page():
    raw = urllib.request.urlopen(CDP + "/json/list", timeout=5).read()
    targets = json.loads(raw)
    for t in targets:
        if t.get("type") == "page" and t.get("title") == "Cherry Studio":
            return t["webSocketDebuggerUrl"]
    for t in targets:
        if t.get("type") == "page":
            return t["webSocketDebuggerUrl"]
    return None


async def run_session():
    ws_url = find_main_page()
    if not ws_url:
        return False
    log_line(CONSOLE_LOG, f"=== attach {time.strftime('%Y-%m-%d %H:%M:%S')} {ws_url} ===")
    msg_id = 0

    async with websockets.connect(ws_url, max_size=None, ping_interval=20) as ws:
        async def send(method):
            nonlocal msg_id
            msg_id += 1
            await ws.send(json.dumps({"id": msg_id, "method": method, "params": {}}))

        await send("Runtime.enable")
        await send("Performance.enable")

        async def sampler():
            while True:
                await asyncio.sleep(INTERVAL_S)
                await send("Performance.getMetrics")

        async def receiver():
            async for raw in ws:
                try:
                    m = json.loads(raw)
                except Exception:
                    continue
                method = m.get("method")
                if method == "Runtime.consoleAPICalled":
                    p = m.get("params", {})
                    parts = []
                    for a in p.get("args", []):
                        parts.append(str(a.get("value", a.get("description", "")))[:240])
                    log_line(CONSOLE_LOG, f"{time.strftime('%H:%M:%S')} [{p.get('type')}] {' | '.join(parts)}")
                elif method == "Runtime.exceptionThrown":
                    d = (m.get("params") or {}).get("exceptionDetails", {})
                    log_line(CONSOLE_LOG, f"{time.strftime('%H:%M:%S')} [EXCEPTION] {str(d)[:600]}")
                elif m.get("id") and isinstance(m.get("result"), dict) and "metrics" in m["result"]:
                    md = {x["name"]: x["value"] for x in m["result"]["metrics"]}
                    log_line(
                        HEAP_CSV,
                        "{ts},{heapUsed:.1f},{heapTotal:.1f},{nodes},{listeners},{docs}".format(
                            ts=time.strftime("%H:%M:%S"),
                            heapUsed=md.get("JSHeapUsedSize", 0) / MB,
                            heapTotal=md.get("JSHeapTotalSize", 0) / MB,
                            nodes=int(md.get("Nodes", -1)),
                            listeners=int(md.get("JSEventListeners", -1)),
                            docs=int(md.get("Documents", -1)),
                        ),
                    )

        await asyncio.gather(sampler(), receiver())
    return True


def main():
    if not os.path.exists(HEAP_CSV):
        log_line(HEAP_CSV, "ts,heapUsedMB,heapTotalMB,nodes,jsListeners,documents")
    print(f"[cdp_probe] watching {CDP} -> {HEAP_CSV}")
    while True:
        try:
            ok = asyncio.run(run_session())
            if not ok:
                print("[cdp_probe] no page target yet; retry in 3s")
                time.sleep(3)
        except KeyboardInterrupt:
            print("[cdp_probe] stopped by user")
            return
        except Exception as e:
            log_line(CONSOLE_LOG, f"=== detached {time.strftime('%Y-%m-%d %H:%M:%S')} reason={e!r} ===")
            print(f"[cdp_probe] detached: {e!r} (retry in 2s)")
            time.sleep(2)


if __name__ == "__main__":
    main()
