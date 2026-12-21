# -*- coding: utf-8 -*-
"""E2 临时探针 2：会话列表锚点形态（只读 + 短锁）。"""
import asyncio
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")

from e2_human_input import cdp_lock, connect_page

JS = r"""(() => {
  const qa=(s)=>Array.from(document.querySelectorAll(s));
  const drag = qa('[data-rfd-drag-handle-draggable-id]').map(e=>e.getAttribute('data-rfd-drag-handle-draggable-id'));
  const rfd = qa('[data-rfd-draggable-id]').map(e=>e.getAttribute('data-rfd-draggable-id'));
  // 左栏候选会话条目：含 时间样式文本 的可点项
  const inspSessions = qa('[data-insp-path*="Session"]').map(e=>e.getAttribute('data-insp-path')).slice(0,20);
  const listbox = qa('[role="listbox"],[role="list"]').length;
  return { drag, rfd, inspSessions, listbox };
})()"""


async def main():
    async with cdp_lock("e2_probe_anchor", expected_seconds=30):
        async with connect_page() as cdp:
            v = await cdp.eval_js(JS)
            print(json.dumps(v, ensure_ascii=False, indent=1))


asyncio.run(main())
