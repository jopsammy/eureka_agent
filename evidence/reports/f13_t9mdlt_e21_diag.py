# -*- coding: utf-8 -*-
"""f13 统一 MDLT 批 · E21 v2：搜索诊断（window.api.idePanel.search 直调）+ 判据链修正跑。

v1 器械缺口（诚实登记）：
  1. UI 搜索 8s 无 hits——防抖/输入事件/引擎三态未分辨 → v2 先直调 api.search 定位
  2. p_other 误选目录（.anchors）→ v2 从树已渲染的根级文件中选
  3. S3 对照含 ts 字段假差异 → v2 排除 ts
  4. getSnapshot 爬法未中 React 19 hook 形态 → v2 多形态尝试（加分项）
"""
import asyncio
import json
import sys
import time
from pathlib import Path

import requests
import websockets

CDP = "http://127.0.0.1:9333"
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9mdlt_e21_samples_v2.json")

samples = []


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("渲染页未找到")


class Cdp:
    def __init__(self):
        self._id = 0

    async def __aenter__(self):
        self.ws = await websockets.connect(get_page_ws(), max_size=80 * 1024 * 1024)
        return self

    async def __aexit__(self, *a):
        await self.ws.close()

    async def call(self, method, params=None, timeout=90):
        self._id += 1
        mid = self._id
        await self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(await asyncio.wait_for(self.ws.recv(), timeout))
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"CDP error: {msg['error']}")
                return msg.get("result", {})

    async def eval(self, expr, timeout=120):
        res = await self.call(
            "Runtime.evaluate",
            {"expression": expr, "awaitPromise": True, "returnByValue": True, "timeout": timeout * 1000},
            timeout=timeout + 15,
        )
        if res.get("exceptionDetails"):
            raise RuntimeError("JS exception: " + json.dumps(res.get("exceptionDetails"), ensure_ascii=False)[:2000])
        return res.get("result", {}).get("value")


JS_API_SEARCH = r"""
(async () => {
  const api = window.api && window.api.idePanel;
  if (!api || typeof api.search !== 'function') return { ok: false, reason: 'no-api', apiKeys: window.api ? Object.keys(window.api.idePanel || {}) : null };
  const t0 = Date.now();
  try {
    const r = await api.search('d:/eureka_agent', '器械脚本备稿', { maxHits: 50 });
    return { ok: true, elapsedMs: Date.now() - t0, hitCount: (r.hits || []).length, truncated: !!r.truncated,
      hits: (r.hits || []).slice(0, 10).map(h => ({ path: h.path, line: h.line, text: (h.text || '').trim().slice(0, 60) })) };
  } catch (e) { return { ok: false, reason: 'throw: ' + String(e).slice(0, 200), elapsedMs: Date.now() - t0 }; }
})()
"""

JS_SNAPSHOT = r"""
(() => {
  const toolbar = document.querySelector('[data-testid="ide-panel-editor-toolbar"]');
  const treePaths = [...document.querySelectorAll('[data-testid="ide-panel"] [data-path]')].map(e => e.dataset.path);
  return {
    panelPresent: !!document.querySelector('[data-testid="ide-panel"]'),
    toolbarPath: toolbar ? toolbar.dataset.path || null : null,
    treePathCount: treePaths.length,
    treePaths: treePaths,
    revealLineCount: document.querySelectorAll('.ide-reveal-line').length,
    editorBody: document.querySelectorAll('[data-testid="ide-panel-editor-body"]').length,
    searchHits: document.querySelectorAll('[data-testid="ide-panel-search-hit"]').length,
  };
})()
"""


def stamp(phase, data):
    samples.append({"phase": phase, "wall": time.strftime("%H:%M:%S"), "data": data})


async def main():
    result = {"probe": "e21_mdlt_v2", "started": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    async with Cdp() as cdp:
        # ---- 诊断：直调 api.search ----
        diag = await cdp.eval(JS_API_SEARCH, timeout=60)
        stamp("diag_api_search", diag)

    OUT.write_text(json.dumps({"result": result, "samples": samples}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(samples, ensure_ascii=False, indent=1)[:3000])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
