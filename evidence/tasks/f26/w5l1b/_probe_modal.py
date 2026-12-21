# -*- coding: utf-8 -*-
"""Read-only/dom probe: inspect AddModel modal structure on dev-45."""
import asyncio
import json
import os
import sys
import time

CDP = "http://127.0.0.1:9378"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live\pw_probe")
from playwright.async_api import async_playwright  # noqa: E402


async def main():
    out = {}
    async with async_playwright() as pw:
        b = await pw.chromium.connect_over_cdp(CDP, timeout=15000)
        pages = [p for ctx in b.contexts for p in ctx.pages]
        page = next((p for p in pages if "5218" in p.url), pages[0])
        await page.evaluate("() => { location.hash = '#/settings/provider?id=deepseek'; }")
        await asyncio.sleep(4)
        out["modal_before"] = await page.evaluate("""() => ({
          modals: [...document.querySelectorAll('.ant-modal')].filter(e=>e.offsetParent!==null).length,
          dialogs: [...document.querySelectorAll('[role=dialog]')].filter(e=>e.offsetParent!==null).length,
          bodyTail: (document.body.innerText||'').slice(-400)
        })""")
        clicked = await page.evaluate("""(() => {
          const btns=[...document.querySelectorAll('button')].filter(e=>e.offsetParent!==null);
          const b=btns.find(x=>x.querySelector('svg.lucide-plus'));
          if(!b) return {found:false};
          b.click(); return {found:true, text:(b.innerText||'').slice(0,40)};
        })()""")
        out["plus_click"] = clicked
        await asyncio.sleep(2)
        out["modal_dom"] = await page.evaluate("""(() => {
          const modal=[...document.querySelectorAll('.ant-modal')].find(e=>e.offsetParent!==null);
          const root = modal || document.body;
          return {
            hasModal: !!modal,
            modalClass: modal ? modal.className : null,
            inputs: [...root.querySelectorAll('input')].map(i=>({type:i.type, ph:i.getAttribute('placeholder'), valLen:(i.value||'').length, cls:(i.className||'').slice(0,50)})),
            buttons: [...root.querySelectorAll('button')].map(b=>({type:b.getAttribute('type'), text:(b.innerText||'').trim().slice(0,30), cls:(b.className||'').slice(0,60), dis:b.disabled})),
            forms: [...root.querySelectorAll('form')].length,
            bodyTail: (document.body.innerText||'').slice(-500)
          };
        })()""")
        open(os.path.join(HERE, "_probe_modal.json"), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=2))
        print(json.dumps(out, ensure_ascii=False, indent=2)[:6000])


if __name__ == "__main__":
    asyncio.run(main())
