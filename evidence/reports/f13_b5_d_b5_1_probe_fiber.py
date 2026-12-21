# -*- coding: utf-8 -*-
"""D-B5-1 探针9：React Fiber 树勘察——「未命名」条目与右侧面板的组件谱系 + 各组件 props。"""
import asyncio
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import cdp_eval  # noqa: E402

PROBE = r"""
(() => {
  function compNames(el) {
    const out = [];
    const key = Object.keys(el).find(k => k.startsWith('__reactFiber$'));
    if (!key) return out;
    let f = el[key];
    let hop = 0;
    while (f && hop < 40) {
      const name = (f.type && (f.type.displayName || f.type.name)) || null;
      if (name && !name.startsWith('Styled')) out.push(name);
      f = f.return; hop++;
    }
    return out.slice(0, 14);
  }
  // 找「未命名」会话条目
  const hits = [...document.querySelectorAll('div')].filter(d => {
    const t = (d.textContent || '').trim();
    return t.length > 0 && t.length < 8 && t.includes('未命名') && d.children.length <= 2;
  });
  const row = hits[hits.length - 1];
  // 找「会话」标题元素
  const t2 = [...document.querySelectorAll('span,div')].filter(e => e.children.length === 0 && (e.textContent || '').trim() === '会话');
  return JSON.stringify({
    rowTree: row ? compNames(row) : null,
    sessTitleTree: t2.length ? compNames(t2[t2.length - 1]) : null
  });
})()"""


async def main():
    print(await cdp_eval(PROBE))

asyncio.run(main())
