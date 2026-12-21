import asyncio
import json
import socket
import sys
import time

sys.path.insert(0, r"d:\eureka_agent\test_reports\f21\live\r4seed")
from r4s_lib import connect_cdp, ev  # noqa: E402


def port_open(p):
    try:
        s = socket.create_connection(("127.0.0.1", p), timeout=0.4)
        s.close()
        return True
    except OSError:
        return False


async def main():
    pw, browser, page = await connect_cdp(9333, 5173, timeout_ms=30000)
    try:
        js = """(() => { try { const b=document.querySelector('[data-eureka="instance-badge"]');
          const st=(window.store&&window.store.getState)?window.store.getState():null;
          const llm=(st&&st.llm)||{};
          return { url: location.href, onboarding: localStorage.getItem('onboarding-completed'),
                   providers: (llm.providers||[]).length, providersWithKey: (llm.providers||[]).filter(p=>p&&p.apiKey).length,
                   badge: !!b, badgeText: b ? (b.textContent||'').trim().slice(0,60) : null,
                   spawnBtn: document.querySelectorAll('[data-eureka="spawn-instance-button"]').length,
                   timeOrigin: performance.timeOrigin }; } catch(e){ return {__err__:String(e)}; } })()"""
        info = await ev(page, js)
        print("PAGE:", json.dumps(info, ensure_ascii=False))
        has = await ev(page, "!!(window.api && window.api.kernel && window.api.kernel.ensureReady)")
        if has:
            res = await ev(page, "window.api.kernel.ensureReady().then(r=>JSON.stringify(r)).catch(e=>'ERR:'+String(e))", timeout_ms=90000)
            print("ensureReady ->", str(res)[:300])
        t0 = time.time()
        while time.time() - t0 < 90:
            if port_open(4096):
                break
            await asyncio.sleep(2)
        print("kernel 4096 up:", port_open(4096))
    finally:
        await browser.close()
        await pw.stop()


asyncio.run(main())
