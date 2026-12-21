# -*- coding: utf-8 -*-
"""diag6: 激活路径交互诊断"""
import asyncio, json, sys
sys.stdout.reconfigure(encoding="utf-8")
from wlib import pw_connect, ev, GET_ACTIVE_JS, wait_for

async def main():
    async with pw_connect(do_prewarm=False) as w:
        page = w.page
        print("initial:", json.dumps(await ev(page, GET_ACTIVE_JS)))
        # A: 会话条目点击（记录前后）
        sids = await ev(page, "Array.from(document.querySelectorAll('[data-rfd-drag-handle-draggable-id]')).map(e => e.getAttribute('data-rfd-drag-handle-draggable-id')).filter(v => /^session_\\d+_/.test(v || ''))")
        print("session items:", len(sids), sids[:2])
        if sids:
            await page.locator(f'[data-rfd-drag-handle-draggable-id="{sids[0]}"]').first.click(timeout=8000)
            await asyncio.sleep(2.5)
            print("after session click:", json.dumps(await ev(page, GET_ACTIVE_JS)))
            print("hash:", await ev(page, "location.hash"), "textarea:", await ev(page, "document.querySelectorAll('textarea').length"))
        # B: eureka 智能体条目
        idx = await ev(page, """(() => {
          const cands = Array.from(document.querySelectorAll('div,span,li')).filter(e => {
            const t = (e.textContent || '').trim();
            return t.includes('eureka') && t.length < 40;
          });
          return cands.map(e => { const r = e.getBoundingClientRect(); return {t: (e.textContent||'').trim().slice(0,30), tag: e.tagName, w: Math.round(r.width), h: Math.round(r.height), y: Math.round(r.y)}; }).slice(0, 8);
        })()""")
        print("eureka candidates:", json.dumps(idx, ensure_ascii=False))

asyncio.run(main())
