# -*- coding: utf-8 -*-
"""T9-J.4 诊断2：绿侧轮搜索 0 hits 归因（reload 后世界线）。"""
import asyncio
import json
import sys
import time

import requests
import websockets

CDP = "http://127.0.0.1:9333"


def get_page_ws():
    for t in requests.get(f"{CDP}/json/list", timeout=5).json():
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("渲染页未找到")


JS = r"""
(async () => {
  const input = document.querySelector('[data-testid="ide-panel-search-input"]');
  if (!input) return { ok: false, reason: 'no-input' };
  const disabled = input.disabled;
  const placeholder = (input.placeholder || '').slice(0, 40);
  // 直调搜索 API（绕过 UI 防抖——链路分解：API 面 vs UI 面）
  let apiDirect = null;
  try {
    const r = await window.api.idePanel.search('d:/eureka_agent', 'Eureka Agent 启动与重启指南');
    apiDirect = { ok: true, hits: (r.hits || []).length, first: r.hits && r.hits[0] ? r.hits[0].path : null };
  } catch (e) { apiDirect = { ok: false, err: String(e).slice(0, 160) }; }
  // UI 面重输
  const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
  setter.call(input, 'live-v2-0-1789162321726');
  input.dispatchEvent(new Event('input', { bubbles: true }));
  const t0 = Date.now();
  let uiHits = -1;
  while (Date.now() - t0 < 15000) {
    await new Promise(r => setTimeout(r, 500));
    const n = document.querySelectorAll('[data-testid="ide-panel-search-hit"]').length;
    if (n > 0) { uiHits = n; break; }
  }
  return { disabled, placeholder, apiDirect, uiHits, inputNow: input.value.slice(0, 30) };
})()
"""


async def main():
    async with websockets.connect(get_page_ws(), max_size=80 * 1024 * 1024) as ws:
        mid = 0

        async def ev(expr, timeout=60):
            nonlocal mid
            mid += 1
            await ws.send(json.dumps({"id": mid, "method": "Runtime.evaluate",
                                      "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
            while True:
                msg = json.loads(await asyncio.wait_for(ws.recv(), timeout))
                if msg.get("id") == mid:
                    return msg.get("result", {}).get("result", {}).get("value")

        d = await ev(JS, timeout=60)
        print(time.strftime("%H:%M:%S"), json.dumps(d, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
