# -*- coding: utf-8 -*-
"""恢复面板 + 终端回放检查。"""
import asyncio
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"d:\eureka_agent\test_reports\f21\live")
from b1_lib import ensure_panel_open, zones  # noqa: E402
from pw_lib import ev, pw_connect  # noqa: E402


async def main():
    async with pw_connect() as w:
        await ensure_panel_open(w.page)
        await asyncio.sleep(2)
        z = await zones(w.page)
        print(json.dumps({k: z.get(k) for k in ("panel_present", "terminal", "terminal_empty",
                                                "terminal_exit", "editor_toolbar_path",
                                                "preview_body", "preview_toggle_state",
                                                "timeline_collapse")}, ensure_ascii=False))
        t = await ev(w.page, "(() => { const h = document.querySelector('[data-testid=\"ide-panel-terminal\"]');"
                             " if (!h) return {present:false};"
                             " return {present:true, text: (h.textContent||'').replace(/\\s+/g,' ').slice(0,150)}; })()")
        print("terminal:", json.dumps(t, ensure_ascii=False))


asyncio.run(main())
