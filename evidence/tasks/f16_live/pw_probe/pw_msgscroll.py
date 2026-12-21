# -*- coding: utf-8 -*-
"""探针：messages-container 真实滚轮向上 + 加载更多观测。"""
import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from pw_lib import pw_connect, ev, log  # noqa: E402

STATE = r"""(() => {
  const el = document.querySelector('.messages-container');
  if (!el) return { found: false };
  const r = el.getBoundingClientRect();
  const inner = el.firstElementChild;
  return { found: true, sh: el.scrollHeight, ch: el.clientHeight, st: el.scrollTop,
           x: r.x + r.width / 2, y: r.y + r.height / 2,
           gov: document.querySelectorAll('[data-gov-block="delegation-group"]').length,
           childCount: el.children.length,
           innerH: inner ? inner.getBoundingClientRect().height : null };
})()"""


async def main():
    async with pw_connect() as w:
        page = w.page
        s0 = await ev(page, STATE)
        print("initial:", json.dumps(s0, ensure_ascii=False))
        if not s0.get("found"):
            return
        await page.mouse.move(s0["x"], s0["y"])
        for i in range(20):
            await page.mouse.wheel(0, -500)
            await asyncio.sleep(0.6)
            s = await ev(page, STATE)
            print(f"wheel {i+1:2}: st={s['st']:.0f}/{s['sh']-s['ch']} sh={s['sh']} ch={s['ch']} gov={s['gov']} innerH={s.get('innerH')}")
            if s.get("gov"):
                print("FOUND GOV GROUP at wheel", i + 1)
                break
        out = os.path.join(HERE, "pw_msgscroll.result.json")
        with open(out, "w", encoding="utf-8") as f:
            json.dump({"initial": s0, "final": s}, f, ensure_ascii=False, indent=1)
        log(f"-> {out}")


asyncio.run(main())
