# -*- coding: utf-8 -*-
"""diag17: 止后委派区终态检视"""
import asyncio, json, sys
sys.stdout.reconfigure(encoding="utf-8")
from wlib import pw_connect, ev

JS = r"""(() => {
  const g = document.querySelector('[data-gov-block="delegation-group"]');
  const grp = g ? { total: g.getAttribute('data-delegation-total'), running: g.getAttribute('data-delegation-running'),
    done: g.getAttribute('data-delegation-done'), failed: g.getAttribute('data-delegation-failed'),
    text: (g.textContent||'').replace(/\s+/g,' ').slice(0,200) } : null;
  let stallStop=0, stallDeleg=0, running=0;
  for (const e of document.querySelectorAll('div,span')) {
    if (e.children.length===0) { const t=(e.textContent||'');
      if (t.includes('停止中')) stallStop++; if (t.includes('正在委派')) stallDeleg++;
      if (/运行中/.test(t)) running++; } }
  return {grp, stallStop, stallDeleg, running,
    delegItems: document.querySelectorAll('[data-delegation-role]').length,
    blocks: document.querySelectorAll('[data-gov-block="delegated-block"]').length};
})()"""

async def main():
    async with pw_connect(do_prewarm=False) as w:
        print(json.dumps(await ev(w.page, JS, timeout_ms=20000), ensure_ascii=False, indent=1))

asyncio.run(main())
