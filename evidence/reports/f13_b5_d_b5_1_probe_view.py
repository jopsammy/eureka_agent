# -*- coding: utf-8 -*-
"""D-B5-1 归因探针4：agents 视图会话列表 DOM 与选中态定位。"""
import asyncio
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import cdp_eval  # noqa: E402

PROBE = r"""
(async () => {
  // 会话条目：Sessions 侧栏的虚拟列表项（draggable）
  const items = [...document.querySelectorAll('[draggable="true"]')].map(el => ({
    text: (el.textContent||'').trim().slice(0,24),
    cls: String(el.className).slice(0,60),
    active: /active|selected/.test(String(el.className))
  })).filter(x => x.text);
  // 页面主体文字采样（找会话标题）
  const body = (document.body.innerText||'').slice(0, 600);
  // 页面内 fetch children 试验（用页面自身配置不可得——跳过）
  return JSON.stringify({ itemN: items.length, items: items.slice(0,10), bodyHead: body });
})()"""


async def main():
    print(await cdp_eval(PROBE))

asyncio.run(main())
