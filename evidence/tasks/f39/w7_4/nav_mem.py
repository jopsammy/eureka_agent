# -*- coding: utf-8 -*-
import asyncio, os, sys, time, psutil
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common
import live_common as L


def rss(pid):
    try:
        return round(psutil.Process(pid).memory_info().rss / 1048576, 1)
    except Exception:
        return None


async def main():
    print("before renderer", rss(35784), "avail", L.free_mb())
    async with L.C.Cdp() as cdp:
        await cdp.eval("(location.hash='#/', true)")
    await asyncio.sleep(6)
    print("after home renderer", rss(35784), "avail", L.free_mb())
    async with L.C.Cdp() as cdp:
        await L.ensure_agents(cdp, 20)
    await asyncio.sleep(4)
    print("back agents renderer", rss(35784), "avail", L.free_mb())


asyncio.run(main())
