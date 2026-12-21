# -*- coding: utf-8 -*-
"""K2 收口尝试（搜索路径开文件，避开树重渲；30s 宽限时距）。"""
import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from b1_lib import click_selector_or_none, dump  # noqa: E402
from pw_lib import ev, pw_connect  # noqa: E402
from pw_e2lib import wait_for  # noqa: E402


async def gev(page, js, t=30):
    return await ev(page, js, timeout_ms=t * 1000)


async def main():
    out = {}
    async with pw_connect() as w:
        page = w.page
        z = await gev(page, "(() => ({panel: !!document.querySelector('[data-testid=\"ide-panel\"]'),"
                            " toolbar: document.querySelector('[data-testid=\"ide-panel-editor-toolbar\"]')?.getAttribute('data-path') ?? '',"
                            " search: document.querySelectorAll('[data-testid=\"ide-panel-search\"]').length}))()")
        print("state:", json.dumps(z, ensure_ascii=False))
        if not z["panel"]:
            print("panel closed — abort")
            dump("k2_search_attempt", {"state": z, "aborted": True})
            return
        if z["toolbar"] != "d:/eureka_agent/test_reports/f21/live/sample_k1.md":
            # 搜索路径
            await gev(page, "(() => { const i = document.querySelector('[data-testid=\"ide-panel-search-input\"]');"
                            " if (!i) return false; i.focus(); return true; })()")
            await asyncio.sleep(0.5)
            await page.keyboard.type("sample_k1.md", delay=20)
            await asyncio.sleep(2.5)
            hits = await gev(page, "document.querySelectorAll('[data-testid=\"ide-panel-search-hit\"]').length")
            print("search hits:", hits)
            out["hits"] = hits
            if hits:
                info = await gev(page, "(() => { const h = document.querySelector('[data-testid=\"ide-panel-search-hit\"]');"
                                       " const r = h.getBoundingClientRect();"
                                       " return {x: r.x + r.width/2, y: r.y + r.height/2, text: (h.textContent||'').slice(0,60)}; })()")
                print("hit:", json.dumps(info, ensure_ascii=False))
                await page.mouse.click(info["x"], info["y"])
                try:
                    await wait_for(page,
                                   "document.querySelector('[data-testid=\"ide-panel-editor-toolbar\"]')?.getAttribute('data-path') === 'd:/eureka_agent/test_reports/f21/live/sample_k1.md'",
                                   timeout=20, desc="file opened via search")
                    print("FILE OPENED via search")
                    out["opened"] = True
                except TimeoutError as e:
                    print("open failed:", str(e)[:120])
                    out["opened"] = False
        else:
            out["opened"] = "already"
        # 若成功打开：读预览态
        if out.get("opened") is True or out.get("opened") == "already":
            s = await gev(page, "(() => { const t = document.querySelector('[data-testid=\"ide-panel-editor-preview-toggle\"]');"
                                " return {data_preview: t?.getAttribute('data-preview') ?? null,"
                                " preview_body: document.querySelectorAll('[data-testid=\"ide-panel-editor-preview\"]').length}; })()")
            print("preview state:", json.dumps(s, ensure_ascii=False))
            out["state"] = s
        dump("k2_search_attempt", out)


asyncio.run(main())
