# -*- coding: utf-8 -*-
"""D-B5-1 探针17：滚轮事件模拟（真实用户路径）触发分页加载。"""
import asyncio
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import cdp_eval  # noqa: E402

WHEEL = r"""
(() => {
  const c = document.getElementById('messages');
  if (!c) return 'NO_CONTAINER';
  for (let i = 0; i < 10; i++) {
    c.dispatchEvent(new WheelEvent('wheel', { deltaY: 800, bubbles: true, cancelable: true }));
  }
  return JSON.stringify({ sh: c.scrollHeight, ch: c.clientHeight, st: c.scrollTop });
})()"""

CHECK = r"""
(() => {
  const govDeleg = [...document.querySelectorAll('.gov-block--delegated-block')].filter(e => e.getBoundingClientRect().height > 5);
  const leaf = [...document.querySelectorAll('span,div')].filter(el => el.children.length === 0);
  const writing = leaf.filter(el => /正在被委派/.test(el.textContent||'')).length;
  const done = leaf.filter(el => /治理锚点已写入|委派异常/.test(el.textContent||'')).length;
  const dlg = [...document.querySelectorAll('button')].filter(b => (b.textContent||'').includes('在委派区查看')).length;
  const msgHeads = [...document.querySelectorAll('[class*="message-header"]')].length;
  const c = document.getElementById('messages');
  return JSON.stringify({ st: c ? Math.round(c.scrollTop) : null, govDelegBlocks: govDeleg.length, writing, done, dlg, msgHeads });
})()"""


async def main():
    for i in range(6):
        print(f'wheel {i+1}:', await cdp_eval(WHEEL))
        await asyncio.sleep(1.5)
        print(f'  check:', await cdp_eval(CHECK))

asyncio.run(main())
