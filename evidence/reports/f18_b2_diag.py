# -*- coding: utf-8 -*-
import asyncio
import io
import json
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live")
from e1_cdp_lib import connect_page, get_page_target
from e2_human_input import cdp_lock

JS = r"""(() => {
  const bs = Array.from(document.querySelectorAll('button')).map(b => ({
    t: (b.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 14),
    r: (r => ({ x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) }))(b.getBoundingClientRect()),
  })).filter(x => x.r.w > 0 && x.t);
  return { hash: location.hash, buttons: bs.slice(0, 20),
           sessions: document.querySelectorAll('[data-rfd-drag-handle-draggable-id]').length,
           delegatedSection: !!document.querySelector('[data-testid="delegated-section"]'),
           textareas: document.querySelectorAll('textarea').length };
})()"""


async def main():
    async with cdp_lock("f18_b2_diag", expected_seconds=60):
        get_page_target()
        async with connect_page() as cdp:
            r = await cdp.eval_js(JS)
            print(json.dumps(r, ensure_ascii=False, indent=1))


asyncio.run(main())
