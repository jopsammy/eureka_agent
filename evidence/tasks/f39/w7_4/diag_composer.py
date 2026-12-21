# -*- coding: utf-8 -*-
import asyncio, json, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common
import live_common as L

DUMP = r"""
(() => {
  const areas = Array.from(document.querySelectorAll('textarea')).map(t => ({
    ph: t.getAttribute('placeholder'), disabled: !!t.disabled, readOnly: !!t.readOnly,
    valueLen: t.value.length, cls: String(t.className).slice(0,60)
  }));
  const btns = Array.from(document.querySelectorAll('button')).map(b => ({
    aria: b.getAttribute('aria-label'), title: b.getAttribute('title'),
    disabled: !!b.disabled, testid: b.getAttribute('data-testid'),
    cls: String(b.className).slice(0,80),
    html: (b.innerHTML||'').slice(0,80)
  })).filter(x => /send|发送|stop|停止|arrow|arrow-up|纸飞机|submit/i.test((x.aria||'')+(x.title||'')+(x.cls||'')+(x.html||'')+(x.testid||'')));
  return { href: location.href, navMode: document.querySelector('[data-nav-mode]')?.getAttribute('data-nav-mode'),
           navCurrent: document.querySelector('[data-nav-current]')?.getAttribute('data-nav-current'),
           areas, btns };
})()
"""


async def main():
    async with L.C.Cdp() as cdp:
        await L.ensure_agents(cdp, 25)
        await L.ensure_madoka_eureka(cdp, 60)
        await cdp.eval(L.CLOSE_PANEL_JS)
        await cdp.eval(r"""
        (() => { const b=Array.from(document.querySelectorAll('button')).find(x=>(x.innerText||'').replace(/\s+/g,'')==='添加会话'); if(b) b.click(); return true; })()
        """)
        await asyncio.sleep(1.5)
        d1 = await cdp.eval(DUMP)
        print("NOW:", json.dumps(d1, ensure_ascii=False, indent=1)[:4000])
        await asyncio.sleep(4)
        d2 = await cdp.eval(DUMP)
        print("AFTER4s:", json.dumps(d2, ensure_ascii=False, indent=1)[:4000])


asyncio.run(main())
