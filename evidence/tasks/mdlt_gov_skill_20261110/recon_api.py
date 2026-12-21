# -*- coding: utf-8 -*-
import asyncio, json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live\pw_probe")
from playwright.async_api import async_playwright
from pw_prewarm import prewarm

CDP = 9382


async def main():
    try:
        await asyncio.wait_for(prewarm("http://127.0.0.1:%d" % CDP), timeout=15)
    except Exception:
        pass
    async with async_playwright() as pw:
        b = await pw.chromium.connect_over_cdp("http://127.0.0.1:%d" % CDP, timeout=10000)
        pages = [p for ctx in b.contexts for p in ctx.pages]
        page = next((p for p in pages if "5222" in p.url), pages[0])
        info = await page.evaluate("""() => {
          const out = { api: [], providerish: [], storeKeys: [] };
          const api = window.api || {};
          out.api = Object.keys(api).sort();
          for (const k of out.api) { if (/provider|model|llm|agent/i.test(k)) out.providerish.push(k); }
          try { const s = window.store.getState(); out.storeKeys = Object.keys(s).sort();
                out.settingsKeys = Object.keys(s.settings||{}).sort();
                out.llm = s.llm ? Object.keys(s.llm) : null;
                out.providers = Array.isArray(s.llm?.providers) ? s.llm.providers.map(p=>p.id) : null;
          } catch(e) { out.storeErr = String(e); }
          return out;
        }""")
        print(json.dumps(info, ensure_ascii=False, indent=2)[:4000])


asyncio.run(main())
