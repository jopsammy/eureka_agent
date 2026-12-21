# -*- coding: utf-8 -*-
"""diag14: store.dispatch 直达试验（setActiveAgentId）"""
import asyncio, json, sys
sys.stdout.reconfigure(encoding="utf-8")
from wlib import pw_connect, ev, GET_ACTIVE_JS, EUREKA_AGENT

async def main():
    async with pw_connect(do_prewarm=False) as w:
        page = w.page
        has = await ev(page, "typeof window.store.dispatch", timeout_ms=15000)
        print("dispatch type:", has)
        r = await ev(page, f"""(() => {{
          try {{
            window.store.dispatch({{ type: 'runtime/setActiveAgentId', payload: {json.dumps(EUREKA_AGENT)} }});
            return {{dispatched: true}};
          }} catch (e) {{ return {{err: String(e).slice(0,150)}}; }}
        }})()""", timeout_ms=15000)
        print("dispatch:", r)
        await asyncio.sleep(1.5)
        print("active:", json.dumps(await ev(page, GET_ACTIVE_JS)))

asyncio.run(main())
