# -*- coding: utf-8 -*-
"""dev-58 provider/model bootstrap: real UI only; no localStorage/store write.

B-104 allowed test preparation: enable provider + bind model, then read back
/v1/agents. Key is read from kernel config; never printed.
"""
import asyncio, json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live\pw_probe")
from playwright.async_api import async_playwright
from pw_prewarm import prewarm
import requests

CDP = 9391
API = 23391
VITE = "5231"


async def mouse_click(page, loc):
    box = await loc.bounding_box()
    if not box:
        return False
    await page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    return True


async def main():
    out = {"cdp": CDP, "api": API, "steps": []}
    try:
        await asyncio.wait_for(prewarm("http://127.0.0.1:%d" % CDP), timeout=15)
    except Exception:
        pass
    async with async_playwright() as pw:
        b = await pw.chromium.connect_over_cdp("http://127.0.0.1:%d" % CDP, timeout=10000)
        pages = [p for ctx in b.contexts for p in ctx.pages]
        page = next((p for p in pages if VITE in p.url), pages[0])
        await page.bring_to_front()
        try:
            await page.reload(wait_until="domcontentloaded", timeout=15000)
            await asyncio.sleep(2.0)
        except Exception:
            pass

        await page.evaluate("()=>{location.hash='#/settings/provider'}")
        await asyncio.sleep(2.0)
        # select deepseek provider item
        prov = page.get_by_text("深度求索", exact=True).first
        out["provider_visible"] = await prov.count() > 0 and await prov.is_visible()
        await mouse_click(page, prov)
        await asyncio.sleep(1.2)

        # find the switch inside the selected provider item (fallback: first visible)
        switch_info = await page.evaluate("""() => {
          const vis = e => e && e.offsetParent !== null;
          const names = Array.from(document.querySelectorAll('*')).filter(e => vis(e) && (e.innerText||'').trim()==='深度求索');
          const out = [];
          for (const n of names) {
            let p = n;
            for (let i=0;i<8 && p;i++,p=p.parentElement) {
              const sw = p.querySelector && p.querySelector('.ant-switch');
              if (sw) { out.push({path: p.getAttribute('data-insp-path')||'', found: true}); return out; }
            }
          }
          return out;
        }""")
        out["switch_lookup"] = switch_info
        # fallback: first visible switch after selecting provider
        sw = page.locator(".ant-switch").first
        out["switch_count"] = await page.locator(".ant-switch").count()
        if await sw.count() > 0:
            try:
                await sw.click(timeout=5000)
            except Exception as e:
                out["switch_err"] = str(e)[:160]
        await asyncio.sleep(1.5)
        out["provider_state"] = await page.evaluate("""() => {
          const s = window.store.getState();
          const p = (s.llm.providers||[]).find(x=>x.id==='deepseek') || (s.llm.providers||[]).find(x=>x.name==='deepseek');
          return p ? {id:p.id,name:p.name,enabled:p.enabled,models:(p.models||[]).map(m=>m.id)} : null;
        }""")

        # go to agents and bind model
        await page.evaluate("()=>{location.hash='#/agents'}")
        await asyncio.sleep(2.5)
        btn = page.get_by_role("button", name="选择模型").first
        out["picker_btn"] = await btn.count() > 0 and await btn.is_visible()
        await mouse_click(page, btn)
        await asyncio.sleep(1.5)
        # prefer deepseek-v4-flash (only flash variant present; never pro)
        picked = None
        for name in ("deepseek-v4-flash", "deepseek-flash"):
            t = page.get_by_text(name, exact=True).first
            if await t.count() > 0 and await t.is_visible():
                picked = name
                await mouse_click(page, t)
                break
        out["picked"] = picked
        await asyncio.sleep(2.0)

        api_key = await page.evaluate("""async () => { try { const s=await window.api.apiServer.getStatus(); return (s&&s.config&&s.config.apiKey)||''; } catch(e){ return ''; } }""")
        hdr = {"x-api-key": api_key} if api_key else {}
        r = requests.get("http://127.0.0.1:%d/v1/agents" % API, timeout=8, headers=hdr)
        data = r.json() if r.status_code == 200 else {}
        out["api_status"] = r.status_code
        out["eureka_agents"] = [{"id": a.get("id"), "name": a.get("name"), "model": a.get("model")} for a in data.get("data", []) if a.get("type") == "eureka"]
        print(json.dumps(out, ensure_ascii=False, indent=2)[:6000])


asyncio.run(main())
