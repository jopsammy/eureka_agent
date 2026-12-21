# -*- coding: utf-8 -*-
"""探针：真实滚轮向上搜索委派组锚点（验证 scroll_search_gov_group）。"""
import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from pw_e2lib import scroll_search_gov_group, ev  # noqa: E402
from pw_lib import pw_connect, log  # noqa: E402


async def main():
    async with pw_connect() as w:
        page = w.page
        r = await scroll_search_gov_group(page, max_wheels=50)
        print("search:", json.dumps(r, ensure_ascii=False)[:600])
        if r.get("found"):
            gs = await ev(page, r"""(() => {
  const g = document.querySelector('[data-gov-block="delegation-group"]');
  return { total: g.getAttribute('data-delegation-total'), failed: g.getAttribute('data-delegation-failed'),
           blocks: g.querySelectorAll('[data-gov-block="delegated-block"]').length,
           activeItems: g.querySelectorAll('.ant-collapse-item-active').length };
})()""")
            print("group state:", json.dumps(gs, ensure_ascii=False))
        out = os.path.join(HERE, "pw_scroll_search.result.json")
        with open(out, "w", encoding="utf-8") as f:
            json.dump(r, f, ensure_ascii=False, indent=1)
        log(f"-> {out}")


asyncio.run(main())
