# -*- coding: utf-8 -*-
"""diag11: 头部按钮清单"""
import asyncio, json, sys
sys.stdout.reconfigure(encoding="utf-8")
from wlib import pw_connect, ev

JS = r"""(() => {
  const vis = (e) => !!(e.offsetWidth || e.offsetHeight);
  const cands = Array.from(document.querySelectorAll('button, [role="button"], a')).filter(vis);
  return cands.slice(0, 32).map(e => {
    const r = e.getBoundingClientRect();
    return {tag: e.tagName, text: (e.textContent||'').replace(/\s+/g,' ').trim().slice(0,30), title: e.title||null, x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width)};
  });
})()"""

async def main():
    async with pw_connect(do_prewarm=False) as w:
        r = await ev(w.page, JS, timeout_ms=20000)
        print(json.dumps(r, ensure_ascii=False, indent=0)[:3500])

asyncio.run(main())
