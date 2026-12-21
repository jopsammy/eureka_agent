import asyncio
import json
import sys

sys.path.insert(0, r"d:\eureka_agent\test_reports\f21\live\r4seed")
from r4s_lib import connect_cdp, ev  # noqa: E402


async def main():
    pw, browser, page = await connect_cdp(9433, 5273, timeout_ms=30000)
    try:
        js = """(() => { try { const st=window.store.getState(); const llm=st.llm||{};
          return { url: location.href, timeOrigin: performance.timeOrigin,
                   onboarding: localStorage.getItem('onboarding-completed'),
                   providers: (llm.providers||[]).length,
                   providersWithKey: (llm.providers||[]).filter(p=>p&&p.apiKey).length,
                   defaultModel: llm.defaultModel ? (llm.defaultModel.id||null) : null,
                   spawnBtn: document.querySelectorAll('[data-eureka="spawn-instance-button"]').length,
                   textareas: document.querySelectorAll('textarea').length,
                   title: document.title }; } catch(e){ return {__err__:String(e)}; } })()"""
        print(json.dumps(await ev(page, js), ensure_ascii=False))
    finally:
        await browser.close()
        await pw.stop()


asyncio.run(main())
