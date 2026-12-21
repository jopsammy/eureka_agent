# -*- coding: utf-8 -*-
"""状态恢复与勘察：maximized 识别 → 还原 → 面板/预览/终端实况。"""
import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from b1_lib import click_selector_or_none, dump, zones  # noqa: E402
from pw_e2lib import wait_for  # noqa: E402
from pw_lib import ev, pw_connect  # noqa: E402


async def main():
    async with pw_connect() as w:
        page = w.page
        out = {}
        out["before"] = await zones(page)
        out["editor_attr"] = await ev(page, "document.querySelector('[data-testid=\"ide-panel-editor\"]')?.getAttribute('data-maximized')")
        if out["editor_attr"] == "true":
            r = await click_selector_or_none(page, '[data-testid="ide-panel-editor-maximize"]')
            out["unmaximize_click"] = r
            await asyncio.sleep(1.5)
            out["after"] = await zones(page)
            out["editor_attr_after"] = await ev(page, "document.querySelector('[data-testid=\"ide-panel-editor\"]')?.getAttribute('data-maximized')")
        # 终端实况（还原后）
        out["terminal_state"] = await ev(page, r"""(() => {
          const host = document.querySelector('[data-testid="ide-panel-terminal"]');
          if (!host) return {present: false};
          return {present: true,
                  empty_overlay: document.querySelectorAll('[data-testid="ide-panel-terminal-empty"]').length,
                  exit: document.querySelector('[data-testid="ide-panel-terminal-exit"]')?.getAttribute('data-exit') ?? null,
                  text_head: (host.textContent || '').replace(/\s+/g, ' ').slice(0, 120)};
        })()""")
        dump("diag_state_restore", out)
        print(json.dumps(out, ensure_ascii=False, indent=1))


asyncio.run(main())
