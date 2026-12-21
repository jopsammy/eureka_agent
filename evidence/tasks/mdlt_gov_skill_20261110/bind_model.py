# -*- coding: utf-8 -*-
import asyncio, json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live\pw_probe")
from playwright.async_api import async_playwright
from pw_prewarm import prewarm
import requests

CDP = 9382
API = 23382


async def main():
    try:
        await asyncio.wait_for(prewarm("http://127.0.0.1:%d" % CDP), timeout=15)
    except Exception:
        pass
    async with async_playwright() as pw:
        b = await pw.chromium.connect_over_cdp("http://127.0.0.1:%d" % CDP, timeout=10000)
        pages = [p for ctx in b.contexts for p in ctx.pages]
        page = next((p for p in pages if "5222" in p.url), pages[0])
        await page.bring_to_front()
        await page.evaluate("()=>{location.hash='#/agents'}")
        await asyncio.sleep(2.0)
        out = {}
        try:
            await page.get_by_role("button", name="选择模型").first.click(timeout=5000)
            await asyncio.sleep(1.0)
            await page.get_by_text("deepseek-v4-flash", exact=True).first.click(timeout=8000)
            out["picked"] = "deepseek-v4-flash"
        except Exception as e:
            out["pick_err"] = str(e)[:200]
        await asyncio.sleep(2.0)

        api_key = await page.evaluate("""async () => { try { const s=await window.api.apiServer.getStatus(); return (s&&s.config&&s.config.apiKey)||''; } catch(e){ return ''; } }""")
        hdr = {"x-api-key": api_key} if api_key else {}
        r = requests.get("http://127.0.0.1:%d/v1/agents" % API, timeout=8, headers=hdr)
        out["agents_status"] = r.status_code
        try:
            data = r.json()
            out["eureka_agents"] = [{"id": a.get("id"), "name": a.get("name"), "model": a.get("model")} for a in data.get("data", []) if a.get("type") == "eureka"]
            out["all_models"] = [{"name": a.get("name"), "model": a.get("model")} for a in data.get("data", [])][:10]
        except Exception as e:
            out["agents_parse_err"] = str(e)[:120]
        ui = await page.evaluate("""() => ({ body: (document.body.innerText||'').slice(0,500) })""")
        out["ui"] = ui
        print(json.dumps(out, ensure_ascii=False, indent=2)[:4000])


asyncio.run(main())
