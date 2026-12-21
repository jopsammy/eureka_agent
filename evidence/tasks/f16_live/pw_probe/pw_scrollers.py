# -*- coding: utf-8 -*-
"""探针：列出可滚动容器候选（按 delta 排序）。"""
import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from pw_lib import pw_connect, ev, log  # noqa: E402

JS = r"""(() => {
  const els = Array.from(document.querySelectorAll('body *'))
    .filter(e => e.scrollHeight > e.clientHeight + 20);
  els.sort((a, b) => (b.scrollHeight - b.clientHeight) - (a.scrollHeight - a.clientHeight));
  return els.slice(0, 12).map(e => {
    const r = e.getBoundingClientRect();
    return {
      tag: e.tagName, insp: e.getAttribute('data-insp-path'),
      cls: (e.className && typeof e.className === 'string') ? e.className.slice(0, 80) : null,
      sh: e.scrollHeight, ch: e.clientHeight, st: e.scrollTop,
      x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height),
    };
  });
})()"""


async def main():
    async with pw_connect() as w:
        r = await ev(w.page, JS)
        for i, e in enumerate(r):
            print(f"{i:2} tag={e['tag']:6} sh={e['sh']:7} ch={e['ch']:6} st={e['st']:7} rect=({e['x']},{e['y']},{e['w']}x{e['h']}) insp={e['insp']}")
            if e.get('cls'):
                print(f"    cls={e['cls']}")
        out = os.path.join(HERE, "pw_scrollers.result.json")
        with open(out, "w", encoding="utf-8") as f:
            json.dump(r, f, ensure_ascii=False, indent=1)
        log(f"-> {out}")


asyncio.run(main())
