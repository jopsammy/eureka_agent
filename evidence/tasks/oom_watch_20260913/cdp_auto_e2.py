# -*- coding: utf-8 -*-
"""OOM 排查：面板开启自动触发实验（E2，2026-09-13）

用途：轮询等待 IDE 面板挂载（帧路径存在的前提），一旦检测到挂载即自动执行受控复现：
记录基线 → 2000 文件风暴 → 采 CDP 侧指标（JS heap / DOM / CSSOM 规则数）三段快照 →
输出报告。进程级内存由 renderer_mem.csv 采样器并行记录，事后合并。

变更文档：.trae/documents/20260913_模块0_渲染进程OOM排查与插桩.md
用法：python cdp_auto_e2.py
"""
import asyncio
import json
import os
import shutil
import time
import urllib.request

import websockets

CDP = "http://127.0.0.1:9222"
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
STORM_DIR = r"d:\eureka_agent\sandbox\f7_storm_probe"
POLL_S = 5
STORM_FILES = 2000

PROBE_JS = """
(function () {
  var ruleCount = 0;
  for (var i = 0; i < document.styleSheets.length; i++) {
    try { ruleCount += (document.styleSheets[i].cssRules || []).length; } catch (e) {}
  }
  return JSON.stringify({
    nodes: document.getElementsByTagName('*').length,
    cssRules: ruleCount,
    styleSheets: document.styleSheets.length,
    idePanelEls: document.querySelectorAll('[data-testid^="ide-panel"]').length,
    monacoEditors: document.querySelectorAll('.monaco-editor').length,
    xterms: document.querySelectorAll('.xterm').length
  });
})()
"""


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


class Conn:
    def __init__(self, ws):
        self.ws = ws
        self.n = 0

    async def call(self, method, params=None):
        self.n += 1
        mid = self.n
        await self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        while True:
            r = json.loads(await self.ws.recv())
            if r.get("id") == mid:
                return r

    async def snapshot(self, tag):
        heap = (await self.call("Runtime.getHeapUsage")).get("result") or {}
        dom = (await self.call("Memory.getDOMCounters")).get("result") or {}
        ev = await self.call("Runtime.evaluate", {"expression": PROBE_JS, "returnByValue": True})
        val = ((ev.get("result") or {}).get("result") or {}).get("value")
        extra = {}
        if isinstance(val, str):
            try:
                extra = json.loads(val)
            except Exception:
                extra = {}
        rec = {
            "tag": tag,
            "ts": time.strftime("%H:%M:%S"),
            "heapUsedMB": round(heap.get("usedSize", 0) / 1048576.0, 1),
            "embedderMB": round(heap.get("embedderHeapUsedSize", 0) / 1048576.0, 1),
            "backingMB": round(heap.get("backingStorageSize", 0) / 1048576.0, 1),
            "domNodes": dom.get("nodes"),
            "jsListeners": dom.get("jsEventListeners"),
            **extra,
        }
        print("   ", json.dumps(rec, ensure_ascii=False))
        return rec


async def wait_and_run():
    ws_url = pick_page()
    if not ws_url:
        return False
    async with websockets.connect(ws_url, max_size=None, ping_interval=20) as ws:
        conn = Conn(ws)
        print("[auto-e2] 轮询等待 IDE 面板挂载 ...")
        while True:
            ev = await conn.call("Runtime.evaluate", {"expression": PROBE_JS, "returnByValue": True})
            val = ((ev.get("result") or {}).get("result") or {}).get("value")
            info = {}
            if isinstance(val, str):
                try:
                    info = json.loads(val)
                except Exception:
                    pass
            mounted = (info.get("idePanelEls", 0) > 0) or (info.get("nodes", 0) > 1200)
            if mounted:
                print(f"[auto-e2] 面板已挂载: {json.dumps(info, ensure_ascii=False)}")
                break
            await asyncio.sleep(POLL_S)

        report = {"phases": []}
        print("[auto-e2] 基线快照")
        report["phases"].append(await conn.snapshot("baseline"))

        print(f"[auto-e2] 风暴 {STORM_FILES} 文件 -> {STORM_DIR}")
        if os.path.isdir(STORM_DIR):
            shutil.rmtree(STORM_DIR, ignore_errors=True)
        await asyncio.to_thread(make_storm, STORM_DIR, STORM_FILES)
        await asyncio.sleep(5)
        print("[auto-e2] 风暴后 5s 快照")
        report["phases"].append(await conn.snapshot("after5s"))

        await asyncio.sleep(25)
        print("[auto-e2] 风暴后 30s 快照")
        report["phases"].append(await conn.snapshot("after30s"))

        path = os.path.join(OUT_DIR, "e2_report.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        print(f"[auto-e2] written: {path}")

        shutil.rmtree(STORM_DIR, ignore_errors=True)
        print("[auto-e2] storm dir cleaned")
    return True


def main():
    print("[auto-e2] started（等待面板；请勿关闭本进程）")
    while True:
        try:
            ok = asyncio.run(wait_and_run())
            if not ok:
                time.sleep(3)
        except KeyboardInterrupt:
            print("[auto-e2] stopped by user")
            return
        except Exception as e:
            print(f"[auto-e2] error: {e!r} (retry in 3s)")
            time.sleep(3)


if __name__ == "__main__":
    main()
