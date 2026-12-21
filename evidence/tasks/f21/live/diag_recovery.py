# -*- coding: utf-8 -*-
"""等待后探测渲染进程恢复性。"""
import asyncio
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"d:\eureka_agent\test_reports\f16_live\pw_probe")
from pw_lib import ev, pw_connect  # noqa: E402


async def main():
    async with pw_connect() as w:
        page = w.page
        out = await ev(page, r"""({hash: location.hash, t0: Math.round(performance.timeOrigin),
          navType: performance.getEntriesByType('navigation')[0]?.type,
          heap: performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1048576) : null,
          textarea: document.querySelectorAll('textarea').length,
          panel: !!document.querySelector('[data-testid="ide-panel"]')})""")
        print(json.dumps(out, ensure_ascii=False))


asyncio.run(main())
