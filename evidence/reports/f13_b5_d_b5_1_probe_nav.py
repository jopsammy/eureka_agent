# -*- coding: utf-8 -*-
"""D-B5-1 归因探针7：页面世界线判定（timeOrigin/nav type）+ Redux 运行时态直读。"""
import asyncio
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import cdp_eval  # noqa: E402

PROBE = r"""
(() => {
  const nav = performance.getEntriesByType('navigation')[0];
  const po = Math.round(performance.timeOrigin);
  const now = Date.now();
  return JSON.stringify({
    navType: nav ? nav.type : null,
    pageAgeSec: Math.round((now - po) / 1000),
    loadedAt: new Date(po).toISOString(),
    hash: location.hash
  });
})()"""

PROBE2 = r"""
(() => {
  // 从 DOM 反推 Sessions 面板在位性 + 会话条目列表
  const all = document.body.innerText || '';
  const hasSessTitle = all.includes('会话');
  // DelegatedSection 标题
  const hasDelegTitle = all.includes('Delegated');
  // 运行态：React fiber 挂根找 store（dev 模式 __REDUX_STORE__ 不可靠，跳过）
  return JSON.stringify({ hasSessTitle, hasDelegTitle, bodyLen: all.length });
})()"""


async def main():
    print('nav:', await cdp_eval(PROBE))
    print('dom:', await cdp_eval(PROBE2))

asyncio.run(main())
