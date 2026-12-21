# -*- coding: utf-8 -*-
"""T9-P E36/E37 通道 B 真实 GUI 存证（CDP 9333，复用 e26 器械模式）。

E36：既有 profile 迁移 '209' 生效（localStorage settings.topicPosition==='left'
     且 _persist.version===209）+ 会话栏 DOM 位于会话流之左。
E37：IDE 面板 zones 顺序 = ["editor-diff-terminal","tree"] + 最大化态树区消失。
I7：器械自检——reload 类（timeOrigin 变化 + nav_type）/ DOM 类（锚点命中>0）/
    进程类（端口 owner 对账，由外层 PowerShell 落盘）。

用法: python f13_t9p_e36e37_live.py <phase>   phase = dump | assert
"""
import asyncio
import json
import sys
import time
from pathlib import Path

import requests
import websockets

CDP = "http://127.0.0.1:9333"
OUT36 = Path(r"d:\eureka_agent\evidence\T9N\e36")
OUT37 = Path(r"d:\eureka_agent\evidence\T9N\e37")


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("渲染页 target 未找到（dev 5173）")


class Cdp:
    def __init__(self):
        self._id = 0

    async def __aenter__(self):
        self.ws = await websockets.connect(get_page_ws(), max_size=80 * 1024 * 1024)
        return self

    async def __aexit__(self, *a):
        await self.ws.close()

    async def call(self, method, params=None, timeout=60):
        self._id += 1
        mid = self._id
        await self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(await asyncio.wait_for(self.ws.recv(), timeout))
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"CDP error: {msg['error']}")
                return msg.get("result", {})

    async def eval(self, expr, timeout=45):
        res = await self.call(
            "Runtime.evaluate",
            {"expression": expr, "awaitPromise": True, "returnByValue": True},
            timeout=timeout + 15,
        )
        if res.get("exceptionDetails"):
            raise RuntimeError("JS exception: " + json.dumps(res.get("exceptionDetails"), ensure_ascii=False)[:1500])
        return res.get("result", {}).get("value")


NAV_AND_RELOAD = """
(() => { const out = { before: { href: location.href, timeOrigin: performance.timeOrigin } };
  if (!location.href.includes('/agents')) location.hash = '#/agents';
  return out; })()
"""

I7_RELOAD = """
(() => ({ href: location.href, timeOrigin: performance.timeOrigin,
  navType: performance.getEntriesByType('navigation')[0]?.type ?? 'unknown' }))()
"""

READ_PERSIST = """
(() => { const raw = localStorage.getItem('persist:cherry-studio');
  if (!raw) return { present: false };
  const parsed = JSON.parse(raw);
  const settings = typeof parsed.settings === 'string' ? JSON.parse(parsed.settings) : (parsed.settings ?? {});
  const persistRaw = parsed._persist;
  const persist = typeof persistRaw === 'string' ? JSON.parse(persistRaw) : (persistRaw ?? {});
  return { present: true, topicPosition: settings.topicPosition ?? null,
    showTopics: settings.showTopics ?? null, version: persist.version ?? null,
    rehydrated: persist.rehydrated ?? null,
    persistTypeof: typeof persistRaw, persistKeys: persistRaw ? Object.keys(persist) : [] }; })()
"""

READ_STORE = """
(() => (window.store ? { hasStore: true, topicPosition: window.store.getState().settings.topicPosition ?? null,
    showTopics: window.store.getState().settings.showTopics ?? null }
  : { hasStore: false }))()
"""

# E36 DOM：agents 页布局对账——left 布局 = 左栏（AgentSidePanel，宽=--assistants-width）
# 在主区（AgentChat 输入框）之左。showAssistants=false 时左栏收起（AnimatePresence），
# 先幂等 dispatch 展开（e26 器械 ensure 模式——折叠态下列表不渲染）。
E36_ENSURE_AND_DOM = """
(async () => {
  const sleep = (ms) => new Promise((res) => setTimeout(res, ms));
  const s = window.store.getState().settings;
  if (!s.showAssistants) window.store.dispatch({ type: 'settings/setShowAssistants', payload: true });
  await sleep(1300);
  const r = (el) => { if (!el) return null; const b = el.getBoundingClientRect();
    return { x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height) }; };
  const page = document.querySelector('#agent-page');
  const row = page ? Array.from(page.querySelectorAll(':scope div')).find((el) => {
    const cs = getComputedStyle(el);
    return cs.display === 'flex' && cs.flexDirection === 'row' && el.children.length >= 2
      && el.getBoundingClientRect().height > 300;
  }) : null;
  const firstCol = row ? row.children[0] : null;
  const chatInput = document.querySelector('#agent-page textarea');
  const i7 = { pageHits: document.querySelectorAll('#agent-page').length,
    rowFound: Boolean(row), firstColFound: Boolean(firstCol), inputHits: document.querySelectorAll('#agent-page textarea').length };
  const sidebarRect = r(firstCol);
  const inputRect = r(chatInput);
  return { ensure: { showAssistants: window.store.getState().settings.showAssistants,
      topicPosition: window.store.getState().settings.topicPosition },
    i7, sidebarRect, inputRect,
    sidebarLeftOfChat: Boolean(sidebarRect && inputRect && sidebarRect.x < inputRect.x && sidebarRect.w < 420),
    sessionTitles: Array.from((firstCol ?? document).querySelectorAll('[title]'))
      .map((el) => el.getAttribute('title')).slice(0, 5) }; })()
"""

E37_STEPS = """
(async () => {
  const sleep = (ms) => new Promise((res) => setTimeout(res, ms));
  const out = { steps: [] };
  // 1) IDE 面板入口（折叠态 Dock 常驻右缘）
  const toggle = document.querySelector('[data-testid="ide-panel-toggle"]');
  out.toggleFound = Boolean(toggle);
  if (!toggle) { out.abort = 'toggle_not_found'; return out; }
  toggle.click(); await sleep(2500);
  // 2) zones 顺序（I7-DOM：锚点命中计数）
  const zones = () => Array.from(document.querySelectorAll('[data-workspace-zone]'))
    .map((el) => el.getAttribute('data-workspace-zone'));
  out.zones = zones();
  out.zoneCount = document.querySelectorAll('[data-workspace-zone]').length;
  // 3) 最大化 → 树区消失；还原 → 树区恢复
  const maxBtn = document.querySelector('[data-testid="ide-panel-editor-maximize"]');
  out.maxBtnFound = Boolean(maxBtn);
  if (maxBtn) {
    maxBtn.click(); await sleep(900);
    out.zonesAfterMax = zones();
    out.maxAttr = document.querySelector('[data-testid="ide-panel"] [data-editor-maximized]')?.getAttribute('data-editor-maximized') ?? null;
    const restore = document.querySelector('[data-testid="ide-panel-editor-maximize"]');
    if (restore) { restore.click(); await sleep(900); out.zonesAfterRestore = zones(); }
  }
  // 4) 收纳面板（还原现场）
  const fold = document.querySelector('[data-testid="ide-panel-toggle"]');
  if (fold) { fold.click(); await sleep(1200); out.foldedPanelGone = !document.querySelector('[data-testid="ide-panel"]'); }
  return out; })()
"""


async def main():
    phase = sys.argv[1] if len(sys.argv) > 1 else "dump"
    async with Cdp() as cdp:
        result = {"phase": phase, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}

        if phase == "dump":
            result["nav_before"] = await cdp.eval(NAV_AND_RELOAD)
            result["reload"] = await cdp.eval("location.reload(); 'reloading'")
            await asyncio.sleep(7)
            result["i7_after_reload"] = await cdp.eval(I7_RELOAD)
            result["persist"] = await cdp.eval(READ_PERSIST)
            result["store"] = await cdp.eval(READ_STORE)
            result["dom_probe"] = await cdp.eval(E36_DOM)
        elif phase == "assert":
            # E36 断言（reload 后稳定态：设置值 + 左栏布局对账）
            result["i7_reload"] = await cdp.eval(I7_RELOAD)
            result["persist"] = await cdp.eval(READ_PERSIST)
            result["store"] = await cdp.eval(READ_STORE)
            result["e36_dom"] = await cdp.eval(E36_ENSURE_AND_DOM, timeout=60)
            # E37 断言（IDE 面板开合 + 最大化）
            result["e37"] = await cdp.eval(E37_STEPS, timeout=60)
        else:
            raise SystemExit("phase 必须是 dump|assert")

        out = OUT36 if phase == "dump" else OUT37
        path = out / f"evidence_live_{phase}.json"
        path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
