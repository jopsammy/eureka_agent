# -*- coding: utf-8 -*-
"""quick recon: 侧栏按钮文本 + 活动会话态（L-1 首跑失败归因）"""
import asyncio, json, sys, time
sys.stdout.reconfigure(encoding="utf-8")
from wlib import pw_connect, ev, GET_ACTIVE_JS, cdp_lock

RECON_JS = r"""(() => {
  const bs = Array.from(document.querySelectorAll('button'));
  const texts = bs.map(b => (b.textContent || '').trim()).filter(t => t && t.length < 16);
  const addish = bs.filter(b => /添加|新增|新建|Add/i.test((b.textContent || '') + (b.title || '') + (b.getAttribute('aria-label') || '')))
    .map(b => ({text: (b.textContent||'').trim().slice(0,20), title: b.title, aria: b.getAttribute('aria-label')}));
  const items = Array.from(document.querySelectorAll('[data-rfd-drag-handle-draggable-id]'))
    .map(e => e.getAttribute('data-rfd-drag-handle-draggable-id')).filter(v => /^session_\d+_/.test(v || ''));
  return {buttons_sample: texts.slice(0, 40), addish, session_items: items.length, hash: location.hash,
          textareas: document.querySelectorAll('textarea').length};
})()"""

async def main():
    async with cdp_lock("f20_wave_recon", expected_seconds=120, note="recon"):
        async with pw_connect() as w:
            page = w.page
            r = await ev(page, RECON_JS, timeout_ms=20000)
            print(json.dumps(r, ensure_ascii=False, indent=1))
            print("active:", json.dumps(await ev(page, GET_ACTIVE_JS), ensure_ascii=False))

asyncio.run(main())
