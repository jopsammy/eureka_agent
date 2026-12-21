# -*- coding: utf-8 -*-
"""e6c 探针2：扫描 textarea 矩形内可命中 textarea 自身的坐标点（供物理点击）。"""
import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "f16_live")))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "f16_live", "pw_probe")))
from pw_lib import pw_connect, ev  # noqa: E402

JS = r"""(() => {
  const ta = document.querySelector('textarea[data-insp-path*="InputbarCore"]')
        || Array.from(document.querySelectorAll('textarea')).find(t => t.getBoundingClientRect().height > 20);
  if (!ta) return { found: false };
  const r = ta.getBoundingClientRect();
  const hits = [];
  for (let fx = 0.05; fx <= 0.95; fx += 0.05) {
    for (let fy = 0.2; fy <= 0.8; fy += 0.3) {
      const x = r.x + r.width * fx, y = r.y + r.height * fy;
      const el = document.elementFromPoint(x, y);
      if (el === ta) hits.push([Math.round(x), Math.round(y)]);
    }
  }
  // 遮挡者身份：取中心点覆盖元素的 insp 链（向上找带 data-insp-path 的祖先）
  const cx = r.x + r.width / 2, cy = r.y + r.height / 2;
  let el = document.elementFromPoint(cx, cy);
  const chain = [];
  let e = el;
  while (e && chain.length < 8) {
    const insp = e.getAttribute && e.getAttribute('data-insp-path');
    chain.push((e.tagName || '?') + '|' + (insp || '') + '|' + String(e.className || '').slice(0, 40));
    e = e.parentElement;
  }
  return { found: true, rect: { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) },
           hits: hits.slice(0, 12), hitCount: hits.length, centerChain: chain };
})()"""


async def main():
    async with pw_connect() as w:
        print(json.dumps(await ev(w.page, JS), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    asyncio.run(main())
