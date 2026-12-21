# -*- coding: utf-8 -*-
"""叶 T · offset-22 CDP recon (read-only). No clicks/inject. Prints state WITHOUT secrets."""
import asyncio, json, os, sys
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live\pw_probe")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live")
import pw_prewarm
from playwright.async_api import async_playwright

ENDPOINT = "http://127.0.0.1:9355"

RECON_JS = r"""(() => {
  const qa=(s)=>Array.from(document.querySelectorAll(s));
  const tryStore=()=>{
    for (const w of [window]) {
      try { const st = w.store && w.store.getState ? w.store.getState() : null; if (st) return st; } catch(e){}
      try { const st = w.__reduxStore && w.__reduxStore.getState ? w.__reduxStore.getState() : null; if (st) return st; } catch(e){}
    }
    return null;
  };
  const st = tryStore();
  const settings = st && st.settings ? st.settings : null;
  const apiCfg = settings && settings.apiServer ? settings.apiServer : null;
  return {
    hash: location.hash, href: location.href,
    textarea: qa('textarea').length,
    pause_icon: qa('svg.lucide-circle-pause').length,
    send_icon: qa('svg.lucide-send').length,
    madokaEnabled: settings ? settings.madokaEnabled : null,
    apiKey_present: !!(apiCfg && typeof apiCfg.apiKey==='string' && apiCfg.apiKey.trim()),
    apiKey_len: apiCfg && typeof apiCfg.apiKey==='string' ? apiCfg.apiKey.length : 0,
    api_port: apiCfg ? apiCfg.port : null,
    agents: (st && st.agents && st.agents.agents) ? st.agents.agents.map(a=>({id:a.id,type:a.type,model:a.model})) : null,
    body_head: (document.body?.innerText||'').slice(0,140),
  };
})()"""

async def main():
    pr = await pw_prewarm.prewarm(endpoint=ENDPOINT)
    pw = await async_playwright().start()
    try:
        browser = await pw.chromium.connect_over_cdp(ENDPOINT, timeout=15000)
        pages = [p for ctx in browser.contexts for p in ctx.pages]
        page = next((p for p in pages if "5195" in (p.url or "")), pages[0] if pages else None)
        out = {"prewarm_ok": pr.get("ok"), "page_url": page.url if page else None,
               "pages": [p.url[:70] for p in pages]}
        if page:
            out["recon"] = await asyncio.wait_for(page.evaluate(RECON_JS), timeout=10)
        txt = json.dumps(out, ensure_ascii=False, indent=2)
        print(txt)
        outp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "recon_offset22.json")
        open(outp, "w", encoding="utf-8").write(txt)
        print("WROTE", outp)
        await browser.close()
    finally:
        await pw.stop()

asyncio.run(main())
