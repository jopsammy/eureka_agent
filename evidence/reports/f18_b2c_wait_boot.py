# -*- coding: utf-8 -*-
import asyncio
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
  splash: !!document.querySelector('[class*="splash"], [class*="loading"]'),
  delegKeys: document.querySelectorAll('[data-delegation-key]').length
}))()"""


async def main():
    lock = cdp_lock("f18_b2c_wait_boot", expected_seconds=90)
    await asyncio.wait_for(lock.__aenter__(), timeout=60)
    try:
        async with connect_page() as cdp:
            t0 = time.monotonic()
            while time.monotonic() - t0 < 50:
                v = await cdp.eval_js(POLL_JS)
                log(f"poll {v}")
                if v.get("textarea", 0) > 0 or v.get("buttons", 0) > 5:
                    log("BOOTED")
                    return
                await asyncio.sleep(2.5)
            log("STILL BOOTING after 50s")
    finally:
        await lock.__aexit__(None, None, None)


asyncio.run(main())
