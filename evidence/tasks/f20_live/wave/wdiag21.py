# -*- coding: utf-8 -*-
"""diag21: textarea placeholder 盘点"""
import asyncio, json, sys
sys.stdout.reconfigure(encoding="utf-8")
from wlib import pw_connect, ev

async def main():
    async with pw_connect(do_prewarm=False) as w:
        r = await ev(w.page, """(() => Array.from(document.querySelectorAll('textarea')).map(t => ({
            ph: t.placeholder || null, cls: (t.className||'').slice(0,40), vis: !!(t.offsetWidth||t.offsetHeight)
        })))()""", timeout_ms=15000)
        print(json.dumps(r, ensure_ascii=False))

asyncio.run(main())
