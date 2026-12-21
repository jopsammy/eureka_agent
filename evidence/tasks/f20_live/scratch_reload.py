# -*- coding: utf-8 -*-
"""F20 R1 临检：渲染层 reload 恢复 + I7 reload 类自检（timeOrigin/nav_type）。"""
import asyncio
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live\pw_probe")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live")
from pw_lib import pw_connect, ev  # noqa: E402

CHECK_JS = r"""(() => ({
  navType: performance.getEntriesByType('navigation')[0]?.type,
  hash: location.hash,
  addBtn: Array.from(document.querySelectorAll('button')).filter(b => (b.textContent||'').trim() === '添加会话').length,
  sessItems: Array.from(document.querySelectorAll('[data-rfd-drag-handle-draggable-id]')).filter(e => /^session_\d+_/.test(e.getAttribute('data-rfd-drag-handle-draggable-id')||'')).length,
  textarea: document.querySelectorAll('textarea').length,
  btns: document.querySelectorAll('button').length
}))()"""


async def main():
    async with pw_connect(timeout_ms=30000) as w:
        p = w.page
        t0 = await ev(p, "performance.timeOrigin")
        await ev(p, "location.reload()")
        await asyncio.sleep(14)
        t1 = await ev(p, "performance.timeOrigin")
        r = await ev(p, CHECK_JS)
        r["timeOriginBefore"] = t0
        r["timeOriginAfter"] = t1
        r["timeOriginChanged"] = t1 != t0
        print(json.dumps(r, ensure_ascii=False, indent=1))


asyncio.run(main())
