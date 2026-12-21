# -*- coding: utf-8 -*-
"""E5 收尾核验：页面残留（桩/marker/anim）+ 锁文件。"""
import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from e1_cdp_lib import connect_page

CHECK_JS = r"""(() => ({
  swStub: !!window.__e5SwStub,
  residual: document.querySelectorAll('#__e5_residual').length,
  e3markers: document.querySelectorAll('[id^="__e3mkA"], [id^="__e3mkB"]').length,
  animDiv: document.querySelectorAll('#__e1_anim').length,
}))()"""


async def main():
    async with connect_page() as c:
        r = await c.eval_js(CHECK_JS)
        print("page residue:", json.dumps(r, ensure_ascii=False))


asyncio.run(main())
print("lock exists:", os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cdp_run.lock")))
