# -*- coding: utf-8 -*-
"""F20 w6 修正批 — 失败后只读诊断（页面重载/委派组状态/滞留文本）。"""
import asyncio
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live")
from e1_cdp_lib import connect_page
from e2_human_input import cdp_lock

JS = r"""(() => {
  const g = document.querySelector('[data-gov-block="delegation-group"]');
  const stall = Array.from(document.querySelectorAll('div,span'))
    .filter(e => e.children.length === 0 && /运行中/.test(e.textContent || ''))
    .map(e => (e.textContent || '').trim().slice(0, 30)).slice(0, 8);
  return {
    timeOrigin: performance.timeOrigin,
    timeOriginLocal: new Date(performance.timeOrigin).toISOString(),
    now: performance.now(),
    href: location.href,
    e3obs: !!window.__e3obs,
    group: g ? {running: g.getAttribute('data-delegation-running'),
                failed: g.getAttribute('data-delegation-failed'),
                text: (g.textContent || '').replace(/\s+/g, ' ').slice(0, 160)} : null,
    blocks: document.querySelectorAll('[data-gov-block="delegated-block"]').length,
    stall: stall
  };
})()"""


async def main():
    async with cdp_lock("f20_diag_w6fixed", expected_seconds=90, note="read-only post-fail diag"):
        async with connect_page() as cdp:
            r = await cdp.eval_js(JS)
            print(json.dumps(r, ensure_ascii=False, indent=1))


asyncio.run(main())
