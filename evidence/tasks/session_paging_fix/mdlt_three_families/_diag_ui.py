# -*- coding: utf-8 -*-
"""DIAGNOSTIC ONLY (non-evidence): locate add-session control + store keys."""
import asyncio
import json
import urllib.request

from websockets.asyncio.client import connect

CDP = "http://127.0.0.1:9391"
JS = r"""
(() => {
  const all = Array.from(document.querySelectorAll('*'));
  const exact = all.filter(e => (e.textContent || '').trim() === '添加会话')
    .map(e => ({tag: e.tagName, role: e.getAttribute('role'), cls: String(e.className).slice(0,80),
                testid: e.getAttribute('data-testid'), children: e.children.length,
                rect: (e.getBoundingClientRect && (r => ({w: Math.round(r.width), h: Math.round(r.height)}))(e.getBoundingClientRect()) || null)}));
  const near = all.filter(e => /添加会话/.test((e.textContent || '')) && e.children.length <= 2)
    .slice(0, 6).map(e => ({tag: e.tagName, cls: String(e.className).slice(0,80), txt: (e.textContent||'').trim().slice(0,40)}));
  let st = null;
  try { const s = window.store.getState(); st = {
    activeMap: (s.runtime && s.runtime.chat && s.runtime.chat.activeSessionIdMap) || null,
    madokaEnabled: s.settings && s.settings.madokaEnabled,
    apiPort: s.runtime && s.runtime.apiServerActualPort
  }; } catch (e) { st = 'ERR:' + String(e); }
  const sw = document.querySelector('[data-madoka-switch]');
  return { exact, near, store: st,
    switch: sw ? {state: sw.getAttribute('data-madoka-state'), phase: sw.getAttribute('data-madoka-phase')} : null };
})()
"""


async def main():
    info = json.loads(urllib.request.urlopen(CDP + "/json/list", timeout=5).read())
    page = next(p for p in info if p.get("type") == "page" and "5231" in (p.get("url") or ""))
    async with connect(page["webSocketDebuggerUrl"], open_timeout=5, max_size=8 << 20) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": JS, "returnByValue": True, "awaitPromise": True}}))
        while True:
            m = json.loads(await asyncio.wait_for(ws.recv(), timeout=8))
            if m.get("id") == 1:
                print(json.dumps(m.get("result", {}).get("result", {}).get("value", m),
                                 ensure_ascii=False, indent=2))
                return


asyncio.run(main())
