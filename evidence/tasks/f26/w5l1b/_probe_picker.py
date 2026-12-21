# -*- coding: utf-8 -*-
"""Probe the chat model picker DOM around deepseek-flash (read-only)."""
import asyncio
import json
import os
import sys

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
        # close stale modals
        for _ in range(3):
            await page.keyboard.press("Escape")
            await asyncio.sleep(0.3)
        await page.evaluate("() => { location.hash = '#/'; }")
        await asyncio.sleep(3)
        out["home"] = await page.evaluate("() => ({hash:location.hash, bodyTail:(document.body.innerText||'').slice(-300)})")
        opened = await page.evaluate("""(() => {
          const b=[...document.querySelectorAll('button')].filter(e=>e.offsetParent!==null)
            .find(x=>x.querySelector('svg.lucide-chevrons-up-down'));
          if(!b) return {found:false}; b.click(); return {found:true, text:(b.innerText||'').slice(0,40)};
        })()""")
        out["opened"] = opened
        await asyncio.sleep(1.2)
        await page.evaluate("""(() => {
          const mods=[...document.querySelectorAll('.ant-modal')].filter(e=>e.offsetParent!==null);
          const m=mods[mods.length-1]; if(!m) return;
          const inp=[...m.querySelectorAll('input')].find(i=>/搜索模型|Search model/i.test(i.getAttribute('placeholder')||'')) || m.querySelector('input');
          if(!inp) return;
          const setter=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;
          setter.call(inp,'deepseek-flash'); inp.dispatchEvent(new Event('input',{bubbles:true}));
        })()""")
        await asyncio.sleep(2)
        out["dom"] = await page.evaluate(r"""(() => {
          const mods=[...document.querySelectorAll('.ant-modal')].filter(e=>e.offsetParent!==null);
          const m=mods[mods.length-1];
          if(!m) return {found:false};
          const hits=[...m.querySelectorAll('*')].filter(e=>(e.textContent||'').includes('deepseek-flash'));
          return {found:true, modalText:(m.innerText||'').slice(0,400),
            hits: hits.slice(0,12).map(e=>({tag:e.tagName, cls:(e.className&&e.className.toString?e.className.toString():'').slice(0,80),
              txt:(e.textContent||'').trim().slice(0,80), role:e.getAttribute('role'),
              rect:(()=>{const r=e.getBoundingClientRect();return {x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height)};})()}))};
        })()""")
        open(os.path.join(HERE, "_probe_picker.json"), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=2))
        print(json.dumps(out, ensure_ascii=False, indent=2)[:6000])


if __name__ == "__main__":
    asyncio.run(main())
