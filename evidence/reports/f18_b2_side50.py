# -*- coding: utf-8 -*-
"""F18 · 侧栏 50px 溢出定位：列 entry1 子树一级结构与高度。全调用 12s deadline。"""
import asyncio
import json
import sys
import time

sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live")

from e1_cdp_lib import connect_page, get_page_target  # noqa: E402

JS = r"""(() => {
  const sec = document.querySelector('[data-testid="delegated-section"]');
  if (!sec) return { found: false };
  const out = { found: true, vh: innerHeight };
  // sidebar = sec 向上第 3 层（entry1）
  let sb = sec;
  for (let i = 0; i < 3 && sb.parentElement; i++) sb = sb.parentElement;
  out.sbCls = (sb.className || '').toString().slice(0, 80);
  out.sbRect = (r => ({ top: Math.round(r.top), bottom: Math.round(r.bottom), h: Math.round(r.height) }))(sb.getBoundingClientRect());
  // entry1 的一级子树（含兄弟）逐个高度
  out.kids = [];
  for (const k of sb.querySelectorAll(':scope > *')) {
    const r = k.getBoundingClientRect();
    out.kids.push({ tag: k.tagName, cls: (k.className || '').toString().slice(0, 70),
      top: Math.round(r.top), h: Math.round(r.height),
      testid: k.getAttribute('data-testid') || null,
      txt: (k.textContent || '').slice(0, 24) });
  }
  // sec 的上一个兄弟（delegation section 上面是什么）
  const prev = sec.previousElementSibling;
  out.prevSibling = prev ? { cls: (prev.className || '').toString().slice(0, 70),
    rect: (r => ({ top: Math.round(r.top), h: Math.round(r.height) }))(prev.getBoundingClientRect()),
    testid: prev.getAttribute('data-testid') || null } : null;
  // sec 内部一级
  out.secKids = [];
  for (const k of sec.querySelectorAll(':scope > *')) {
    const r = k.getBoundingClientRect();
    out.secKids.push({ tag: k.tagName, cls: (k.className || '').toString().slice(0, 60), top: Math.round(r.top), h: Math.round(r.height) });
  }
  return out;
})()"""


async def main():
    get_page_target()
    async with connect_page() as cdp:
        r = await asyncio.wait_for(cdp.eval_js(JS), timeout=12)
    p = r"D:\eureka_agent\test_reports\f18_b2_side50.json"
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"ts": time.strftime("%Y-%m-%d %H:%M:%S"), **r}, f, ensure_ascii=False, indent=1)
    print(json.dumps(r, ensure_ascii=False, indent=1)[:2200])


asyncio.run(main())
