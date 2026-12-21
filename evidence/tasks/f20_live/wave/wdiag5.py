# -*- coding: utf-8 -*-
"""diag5: 截图 + 按钮清单"""
import asyncio, json, sys
sys.stdout.reconfigure(encoding="utf-8")
from wlib import pw_connect, ev

async def main():
    async with pw_connect(do_prewarm=False) as w:
        page = w.page
        bs = await ev(page, """(() => Array.from(document.querySelectorAll('button')).map(b => ({
            text: (b.textContent||'').trim().slice(0,20), title: b.title || null,
            visible: !!(b.offsetWidth || b.offsetHeight)})))()""", timeout_ms=15000)
        print(json.dumps(bs, ensure_ascii=False))
        body = await ev(page, "(() => (document.body.textContent||'').replace(/\\s+/g,' ').slice(0,400))()", timeout_ms=15000)
        print("BODY:", body)
        await page.screenshot(path="wdiag5_shot.png")
        print("shot saved")

asyncio.run(main())
