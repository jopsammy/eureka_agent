# -*- coding: utf-8 -*-
"""diag22: 清悬挂 Tracing（w6 首跑崩溃残留）"""
import asyncio, json, sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live")
from e1_cdp_lib import connect_page, log


async def main():
    async with connect_page() as cdp:
        try:
            qc = cdp.listen("Tracing.tracingComplete")
            await cdp.send("Tracing.end", timeout=10)
            try:
                tc = await cdp.wait_event(qc, timeout=30, heartbeat_msg="waiting tracingComplete")
                log(f"tracingComplete: {tc}")
            except TimeoutError:
                log("no tracingComplete (no dangling trace)")
            cdp.unlisten("Tracing.tracingComplete", qc)
        except Exception as e:
            log(f"Tracing.end err: {e}")

asyncio.run(main())
