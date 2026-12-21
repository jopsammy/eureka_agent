# -*- coding: utf-8 -*-
"""D-B5-1 预检：修正判据有效性 + Sessions 面板挂载前置验证（不触发委派）。"""
import asyncio
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b5_lib import cdp_eval_sync, deleg_count_dom, deleg_zone_dom, subagent_block_dom  # noqa: E402

TAB = r"""
(() => {
  const btns = [...document.querySelectorAll('button')];
  const tab = btns.find(b => (b.textContent||'').trim() === '会话' && b.getBoundingClientRect().height > 10 && b.getBoundingClientRect().height < 40);
  if (!tab) return 'NO_TAB';
  ['mousedown','mouseup','click'].forEach(t => tab.dispatchEvent(new MouseEvent(t, {bubbles:true})));
  return 'CLICKED';
})()"""

print('subagent_block_dom:', cdp_eval_sync("""
(() => {
  const anchor = [...document.querySelectorAll('.gov-block--delegated-block, [data-gov-block="delegated-block"]')]
    .filter(e => e.getBoundingClientRect().height > 5);
  return JSON.stringify({ blocks: anchor.length, sample: anchor.slice(0,2).map(e => String(e.className).slice(0,60)) });
})()"""))
print('before tab:', deleg_zone_dom())
print('tab click:', cdp_eval_sync(TAB))
time.sleep(2)
print('after tab zone:', deleg_zone_dom())
print('after tab count:', deleg_count_dom())
