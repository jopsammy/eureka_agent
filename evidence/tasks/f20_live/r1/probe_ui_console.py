# -*- coding: utf-8 -*-
import asyncio, json, os, sys
sys.stdout.reconfigure(encoding="utf-8")
HERE = r"D:\eureka_agent\test_reports\f16_live"
sys.path.insert(0, os.path.join(HERE, "pw_probe"))
sys.path.insert(0, HERE)
from pw_lib import pw_connect, ev

async def main():
    async with pw_connect() as w:
        page = w.page
        logs = []
        page.on("console", lambda m: logs.append({"type": m.type, "text": m.text[:300]}))
        page.on("pageerror", lambda e: logs.append({"type": "pageerror", "text": str(e)[:400]}))
        try:
            await page.reload(wait_until="domcontentloaded", timeout=30000)
        except Exception as e:
            logs.append({"type": "reload_err", "text": str(e)[:300]})
        await asyncio.sleep(8)
        out = {"console": logs[:30],
               "root_child": await ev(page, "(document.getElementById('root')||{}).childElementCount"),
               "scripts": await ev(page, "Array.from(document.scripts).map(s=>s.src||'(inline)').slice(0,10)"),
               "vite_client": None}
        try:
            import urllib.request
            r = urllib.request.urlopen("http://127.0.0.1:5173/@vite/client", timeout=6)
            out["vite_client"] = r.status
            r2 = urllib.request.urlopen("http://127.0.0.1:5173/src/renderer/src/main.tsx", timeout=6)
            out["main_tsx"] = r2.status
        except Exception as e:
            out["vite_err"] = str(e)[:200]
        print(json.dumps(out, ensure_ascii=False, indent=1))

asyncio.run(main())
