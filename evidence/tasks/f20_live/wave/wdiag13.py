# -*- coding: utf-8 -*-
"""diag13: 清模态（ESC）后再激活"""
import asyncio, json, sys
sys.stdout.reconfigure(encoding="utf-8")
from wlib import pw_connect, ev, GET_ACTIVE_JS

async def main():
    async with pw_connect(do_prewarm=False) as w:
        page = w.page
        # 模态盘点
        modals = await ev(page, """(() => Array.from(document.querySelectorAll('.ant-modal-wrap')).filter(m => (m.offsetWidth||m.offsetHeight)).map(m => (m.textContent||'').replace(/\\s+/g,' ').slice(0,120)))()""", timeout_ms=15000)
        print("modals:", json.dumps(modals, ensure_ascii=False))
        for _ in range(3):
            await page.keyboard.press("Escape")
            await asyncio.sleep(1)
        modals2 = await ev(page, """(() => Array.from(document.querySelectorAll('.ant-modal-wrap')).filter(m => (m.offsetWidth||m.offsetHeight)).length)()""", timeout_ms=15000)
        print("modals after ESC:", modals2)
        print("active:", json.dumps(await ev(page, GET_ACTIVE_JS)))
        # 关闭后再试点会话条目
        sids = await ev(page, "Array.from(document.querySelectorAll('[data-rfd-drag-handle-draggable-id]')).map(e => e.getAttribute('data-rfd-drag-handle-draggable-id')).filter(v => /^session_\\d+_/.test(v || ''))")
        if sids:
            await page.locator(f'[data-rfd-drag-handle-draggable-id="{sids[0]}"]').first.click(timeout=8000)
            await asyncio.sleep(2.5)
            print("after session click:", json.dumps(await ev(page, GET_ACTIVE_JS)))

asyncio.run(main())
