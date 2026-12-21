# -*- coding: utf-8 -*-
import asyncio, io, json, re, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live\pw_probe")
from playwright.async_api import async_playwright
from pw_prewarm import prewarm

CDP = 9391
KEYFILE = r"D:\eureka_agent\deepseekapi.md"


def load_key():
    t = io.open(KEYFILE, encoding="utf-8-sig").read()
    m = re.search(r"key:\s*([^\s]+)", t)
    return m.group(1).strip() if m else ""


async def main():
    key = load_key()
    print("key_loaded:", bool(key), "len:", len(key))
    try:
        await asyncio.wait_for(prewarm("http://127.0.0.1:%d" % CDP), timeout=15)
    except Exception:
        pass
    async with async_playwright() as pw:
        b = await pw.chromium.connect_over_cdp("http://127.0.0.1:%d" % CDP, timeout=10000)
        pages = [p for ctx in b.contexts for p in ctx.pages]
        page = next((p for p in pages if "5231" in p.url), pages[0])
        await page.bring_to_front()
        # fresh renderer state: close any leftover global model-picker modal
        try:
            await page.reload(wait_until="domcontentloaded", timeout=15000)
            await asyncio.sleep(2.0)
        except Exception:
            pass
        await page.evaluate("()=>{location.hash='#/settings/provider'}")
        await asyncio.sleep(2.0)
        # close leftover model-picker modal from recon via JS (avoid overlay interception)
        for _ in range(3):
            try:
                await page.evaluate("""() => {
                  const el = Array.from(document.querySelectorAll('*')).find(e => e.offsetParent && (e.innerText||'').trim() === 'ESC 关闭');
                  if (el) el.click();
                  document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',code:'Escape',keyCode:27,which:27,bubbles:true}));
                }""")
            except Exception:
                pass
            await asyncio.sleep(0.5)
        await page.get_by_text("深度求索", exact=True).first.click(timeout=5000)
        await asyncio.sleep(1.0)

        pw_input = page.locator("input[type='password']").first
        await pw_input.click()
        await pw_input.fill(key)
        await pw_input.press("Tab")
        await asyncio.sleep(1.5)

        # click "检 测" (spaced) if present
        test_clicked = False
        try:
            btn = page.get_by_role("button", name=re.compile("检\\s*测"))
            if await btn.count() > 0:
                await btn.first.click(timeout=5000)
                test_clicked = True
        except Exception as e:
            print("test_btn_err", str(e)[:120])
        await asyncio.sleep(3.0)

        state = await page.evaluate("""() => {
          const s = window.store.getState();
          const provs = (s.llm && s.llm.providers) ? s.llm.providers.map(p=>({id:p.id, name:p.name, enabled:p.enabled, apiKey_present: !!p.apiKey, models:(p.models||[]).map(m=>m.id)})) : null;
          return { providers: provs, body:(document.body.innerText||'').slice(0,900) };
        }""")
        print(json.dumps({"test_clicked": test_clicked, "state": state}, ensure_ascii=False, indent=2)[:5000])


asyncio.run(main())
