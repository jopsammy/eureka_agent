# -*- coding: utf-8 -*-
import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "f16_live"))

from e1_cdp_lib import connect_page, log  # noqa: E402
from e2_human_input import cdp_lock  # noqa: E402

POLL_JS = r"""(() => ({
  textarea: document.querySelectorAll('textarea').length,
  buttons: document.querySelectorAll('button').length,
  bodyText: (document.body.innerText || '').length,
  delegKeys: document.querySelectorAll('[data-delegation-key]').length,
  nav: performance.getEntriesByType('navigation').map(n => n.type)
}))()"""


async def main():
    lock = cdp_lock("f18_b2c_reload", expected_seconds=90)
    await asyncio.wait_for(lock.__aenter__(), timeout=60)
    try:
        async with connect_page() as cdp:
            q_exc = cdp.listen("Runtime.exceptionThrown")
            await cdp.send("Runtime.enable", timeout=8)
            await cdp.send("Page.enable", timeout=8)
            t_origin_before = await cdp.eval_js("performance.timeOrigin")
            await cdp.send("Page.reload", {"ignoreCache": False}, timeout=10)
            await asyncio.sleep(3.0)
            t_origin_after = await cdp.eval_js("performance.timeOrigin")
            nav = await cdp.eval_js("performance.getEntriesByType('navigation').map(n => n.type)")
            log(f"reload selfcheck: timeOrigin {t_origin_before} -> {t_origin_after} nav={nav}")
            t0 = time.monotonic()
            while time.monotonic() - t0 < 45:
                v = await cdp.eval_js(POLL_JS)
                log(f"poll {v}")
                if v.get("textarea", 0) > 0 or v.get("buttons", 0) > 5:
                    log("BOOTED")
                    break
                await asyncio.sleep(2.5)
            excs = []
            while not q_exc.empty():
                m = q_exc.get_nowait()
                d = m.get("exceptionDetails", {})
                excs.append((d.get("text", "") + " " + str((d.get("exception") or {}).get("description", "")))[:220])
            print("exceptions:", json.dumps(excs[-6:], ensure_ascii=False, indent=1))
    finally:
        await lock.__aexit__(None, None, None)


asyncio.run(main())
