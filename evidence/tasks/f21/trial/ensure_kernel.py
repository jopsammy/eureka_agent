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
    pw, browser, page = await connect_cdp(9433, 5273, timeout_ms=30000)
    try:
        has = await ev(page, "!!(window.api && window.api.kernel && window.api.kernel.ensureReady)")
        print("has ensureReady:", has)
        res = await ev(page, "window.api.kernel.ensureReady().then(r=>JSON.stringify(r)).catch(e=>'ERR:'+String(e))", timeout_ms=90000)
        print("ensureReady ->", str(res)[:600])
        t0 = time.time()
        up = False
        while time.time() - t0 < 90:
            if port_open(4196):
                up = True
                break
            await asyncio.sleep(2)
        print("kernel 4196 up:", up)
        if up:
            try:
                import urllib.request
                with urllib.request.urlopen("http://127.0.0.1:4196/api/health", timeout=5) as r:
                    print("health:", r.status, r.read()[:200])
            except Exception as e:
                print("health err:", e)
    finally:
        await browser.close()
        await pw.stop()


asyncio.run(main())
