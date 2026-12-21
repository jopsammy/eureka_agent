# -*- coding: utf-8 -*-
"""OOM 排查：渲染层 IPC 帧量探针（2026-09-13）

用途：在渲染层注入帧计数器（复用 preload 暴露的 onFsEvent/onTraceEvent/onGateChange/
onTerminalEvent），量化「主进程→渲染层」的 IPC 帧流量——用于判定泄漏是否在 IPC 层
（UI 全摘后仍泄漏，指向该层）。

用法：
  python cdp_ipc_probe.py install   # 注入计数器（幂等）
  python cdp_ipc_probe.py read      # 读取当前计数

变更文档：.trae/documents/20260913_模块0_渲染进程OOM排查与插桩.md
"""
import asyncio
import json
import sys
import urllib.request

import websockets

CDP = "http://127.0.0.1:9222"

INSTALL_JS = """
(function () {
  if (window.__eurekaIpcProbe) return JSON.stringify({ok: true, already: true});
  var st = { fs: 0, trace: 0, gate: 0, term: 0, installedAt: Date.now() };
  window.__eurekaIpcProbe = st;
  try {
    window.api.idePanel.onFsEvent(function () { st.fs++; });
    window.api.idePanel.onTraceEvent(function () { st.trace++; });
    window.api.idePanel.onGateChange(function () { st.gate++; });
    window.api.idePanel.onTerminalEvent(function () { st.term++; });
  } catch (e) {
    return JSON.stringify({ ok: false, error: String(e) });
  }
  return JSON.stringify({ ok: true, installed: true });
})()
"""

READ_JS = """
JSON.stringify(window.__eurekaIpcProbe || {missing: true})
"""


def pick_page():
    raw = urllib.request.urlopen(CDP + "/json/list", timeout=5).read()
    for t in json.loads(raw):
        if t.get("type") == "page" and t.get("title") == "Cherry Studio":
            return t["webSocketDebuggerUrl"]
    return None


async def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "read"
    expr = INSTALL_JS if mode == "install" else READ_JS
    ws_url = pick_page()
    if not ws_url:
        print("no page target")
        return
    async with websockets.connect(ws_url, max_size=None) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": expr, "returnByValue": True}}))
        while True:
            r = json.loads(await ws.recv())
            if r.get("id") == 1:
                v = ((r.get("result") or {}).get("result") or {}).get("value")
                print(v)
                return


if __name__ == "__main__":
    asyncio.run(main())
