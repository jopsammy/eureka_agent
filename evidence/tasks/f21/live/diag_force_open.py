# -*- coding: utf-8 -*-
"""面板强开：坐标真实点击 dock toggle + 45s 等待 + 实况。"""
import asyncio
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"d:\eureka_agent\test_reports\f21\live")
from b1_lib import zones  # noqa: E402
from pw_e2lib import wait_for  # noqa: E402
from pw_lib import ev, pw_connect  # noqa: E402


async def main():
    async with pw_connect() as w:
        page = w.page
        info = await ev(page, "(() => { const b = document.querySelector('[data-testid=\"ide-panel-toggle\"]');"
                              " if (!b) return {found:false}; const r = b.getBoundingClientRect();"
                              " const hit = document.elementFromPoint(r.x + r.width/2, r.y + r.height/2);"
                              " return {found:true, x: r.x + r.width/2, y: r.y + r.height/2,"
                              " hit_tag: hit ? hit.tagName : null,"
                              " hit_testid: hit ? (hit.closest('[data-testid]')?.getAttribute('data-testid') ?? null) : null,"
                              " title: b.getAttribute('title')}; })()")
        print("toggle info:", json.dumps(info, ensure_ascii=False))
        if info.get("found"):
            await page.mouse.click(info["x"], info["y"])
            try:
                await wait_for(page, "!!document.querySelector('[data-testid=\"ide-panel\"]')",
                               timeout=45, desc="panel mounted")
                print("PANEL OPEN")
            except TimeoutError:
                print("STILL CLOSED after 45s")
        z = await zones(page)
        print(json.dumps({k: z.get(k) for k in ("panel_present", "terminal", "terminal_empty",
                                                "editor_toolbar_path", "preview_body",
                                                "preview_toggle_state")}, ensure_ascii=False))


asyncio.run(main())
