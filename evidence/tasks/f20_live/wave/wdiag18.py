# -*- coding: utf-8 -*-
"""diag18: 添加会话点击行为复盘"""
import asyncio, json, sys
sys.stdout.reconfigure(encoding="utf-8")
from wlib import pw_connect, ev, GET_ACTIVE_JS

async def main():
    async with pw_connect(do_prewarm=False) as w:
        page = w.page
        print("active before:", json.dumps(await ev(page, GET_ACTIVE_JS)))
        r = await ev(page, """(() => {
          const bs = Array.from(document.querySelectorAll('button'));
          const b = bs.find(x => (x.textContent || '').trim() === '添加会话');
          if (!b) return {found: false};
          b.scrollIntoView({ block: 'center' });
          const rect = b.getBoundingClientRect();
          const x = rect.x + rect.width/2, y = rect.y + rect.height/2;
          const hit = document.elementFromPoint(x, y);
          return {found: true, x, y, w: rect.width, h: rect.height,
                  hit_tag: hit ? hit.tagName : null,
                  hit_in_btn: hit ? (hit === b || b.contains(hit)) : false,
                  hit_text: hit ? (hit.textContent||'').trim().slice(0,30) : null,
                  disabled: b.disabled, cls: (b.className||'').slice(0,60)};
        })()""")
        print("button probe:", json.dumps(r, ensure_ascii=False))
        if r.get("found"):
            await page.mouse.click(r["x"], r["y"])
            await asyncio.sleep(2.5)
            print("active after click:", json.dumps(await ev(page, GET_ACTIVE_JS)))
            modals = await ev(page, "Array.from(document.querySelectorAll('.ant-modal-wrap')).filter(m => (m.offsetWidth||m.offsetHeight)).map(m => (m.textContent||'').replace(/\\s+/g,' ').slice(0,80))")
            print("modals:", json.dumps(modals, ensure_ascii=False))
            ta = await ev(page, "document.querySelectorAll('textarea').length")
            print("textarea:", ta)

asyncio.run(main())
