# -*- coding: utf-8 -*-
"""diag4: renderer 存活态（store/挂载/页面清单）"""
import asyncio, json, sys
sys.stdout.reconfigure(encoding="utf-8")
from wlib import pw_connect, ev

async def main():
    async with pw_connect(do_prewarm=True) as w:
        page = w.page
        pages = []
        for ctx in w.browser.contexts:
            pages.extend(ctx.pages)
        print("pages:", [p.url[:60] for p in pages])
        r = await ev(page, """(() => ({
          root_children: document.getElementById('root') ? document.getElementById('root').children.length : -1,
          buttons: document.querySelectorAll('button').length,
          has_store: typeof window.store,
          hash: location.hash,
          textareas: document.querySelectorAll('textarea').length,
          onboarding: localStorage.getItem('onboarding-completed')
        }))()""", timeout_ms=15000)
        print(json.dumps(r, ensure_ascii=False))

asyncio.run(main())
