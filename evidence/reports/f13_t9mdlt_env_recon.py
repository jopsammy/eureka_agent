# -*- coding: utf-8 -*-
"""f13 统一 MDLT 批 · 环境/renderer 状态勘察（E21 前置）。"""
import asyncio
import json
import sys
from pathlib import Path

import requests
import websockets

CDP = "http://127.0.0.1:9333"
BRIDGE = "http://127.0.0.1:8770"
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9mdlt_env_recon.json")


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    pages = []
    for t in targets:
        if t.get("type") == "page":
            pages.append({"url": t.get("url"), "title": t.get("title")})
            if "127.0.0.1:5173" in t.get("url", ""):
                return t["webSocketDebuggerUrl"], pages
    raise RuntimeError(f"5173 渲染页未找到: {pages}")


class Cdp:
    def __init__(self):
        self._id = 0

    async def __aenter__(self):
        ws_url, _ = get_page_ws()
        self.ws = await websockets.connect(ws_url, max_size=80 * 1024 * 1024)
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


RECON_JS = """
(async () => {
  const out = { href: location.href, readyState: document.readyState };
  out.has_store = !!window.store;
  // 工作台路由/关键容器勘察
  const probe = (sel) => document.querySelectorAll(sel).length;
  out.counts = {
    'ide-panel': probe('[data-testid="ide-panel"]'),
    'ide-panel-toggle': probe('[data-testid="ide-panel-toggle"]'),
    'agents-nav': probe('[data-testid="agents-nav"]'),
    'session-list-items': probe('[data-testid="session-list-item"]'),
    'chat-container': probe('[class*="agent-session-messages"]'),
  };
  // 左栏会话行（title 集合，供 B1）
  const titles = [];
  document.querySelectorAll('[data-testid="session-list-item"]').forEach((el, i) => {
    if (i < 40) titles.push((el.textContent || '').trim().slice(0, 60));
  });
  out.session_titles_sample = titles;
  return out;
})()
"""


async def main():
    result = {}
    ws_url, pages = get_page_ws()
    result["cdp_pages"] = pages
    # bridge health
    try:
        r = requests.get(f"{BRIDGE}/healthz", timeout=5)
        result["bridge_healthz"] = {"status": r.status_code, "body": r.text[:200]}
    except Exception as e:
        result["bridge_healthz"] = {"error": repr(e)}
    async with Cdp() as cdp:
        result["renderer"] = await cdp.eval(RECON_JS, timeout=60)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "renderer"}, ensure_ascii=False))
    r = result.get("renderer", {})
    print("renderer:", json.dumps({k: r.get(k) for k in ("href", "readyState", "has_store", "counts")}, ensure_ascii=False))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
