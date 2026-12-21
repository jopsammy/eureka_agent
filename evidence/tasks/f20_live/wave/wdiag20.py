# -*- coding: utf-8 -*-
"""diag20: 页面存活/重载时长检视"""
import asyncio, json, sys
sys.stdout.reconfigure(encoding="utf-8")
from wlib import pw_connect, ev, GET_ACTIVE_JS

JS = """(() => {
  const t0 = performance.timeOrigin;
  return { uptime_s: Math.round((Date.now() - t0) / 1000),
           active: window.store.getState().runtime.chat.activeAgentId,
           ta: document.querySelectorAll('textarea').length,
           hash: location.hash, buttons: document.querySelectorAll('button').length };
})()"""

async def main():
    async with pw_connect(do_prewarm=False) as w:
        p = w.page
        print(json.dumps(await ev(p, JS, timeout_ms=15000)))
        print("active:", json.dumps(await ev(p, GET_ACTIVE_JS)))

asyncio.run(main())
