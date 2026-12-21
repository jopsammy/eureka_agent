# -*- coding: utf-8 -*-
"""D-B5-1 探针16：手动派发 scroll 事件链触发 InfiniteScroll next → 分页加载历史消息。"""
import asyncio
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import cdp_eval  # noqa: E402

TRIGGER = r"""
(() => {
  const c = document.getElementById('messages');
  if (!c) return 'NO_CONTAINER';
  c.scrollTop = c.scrollHeight - c.clientHeight;
  c.dispatchEvent(new Event('scroll', { bubbles: true }));
  window.dispatchEvent(new Event('scroll'));
  return JSON.stringify({ sh: c.scrollHeight, ch: c.clientHeight, st: c.scrollTop });
})()"""

CHECK = r"""
(() => {
  const govDeleg = [...document.querySelectorAll('.gov-block--delegated-block')].filter(e => e.getBoundingClientRect().height > 5);
  const leaf = [...document.querySelectorAll('span,div')].filter(el => el.children.length === 0);
  const writing = leaf.filter(el => /正在被委派/.test(el.textContent||'')).length;
  const done = leaf.filter(el => /治理锚点已写入|委派异常/.test(el.textContent||'')).length;
  const dlg = [...document.querySelectorAll('button')].filter(b => (b.textContent||'').includes('在委派区查看')).length;
  const grp = leaf.filter(el => /委派\s*\(/.test((el.textContent||'').trim())).map(el=>(el.textContent||'').trim().slice(0,34));
  const msgHeads = [...document.querySelectorAll('[class*="message-header"]')].length;
  return JSON.stringify({ govDelegBlocks: govDeleg.length, writing, done, dlg, grp, msgHeads });
})()"""


async def main():
    print('before:', await cdp_eval(CHECK))
    for i in range(8):
        print(f'trigger {i+1}:', await cdp_eval(TRIGGER))
        await asyncio.sleep(1.5)
        print(f'  check:', await cdp_eval(CHECK))

asyncio.run(main())
