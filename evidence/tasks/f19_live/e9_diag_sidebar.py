# -*- coding: utf-8 -*-
import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
F16 = os.path.abspath(os.path.join(HERE, "..", "f16_live"))
sys.path.insert(0, F16)
sys.path.insert(0, os.path.join(F16, "pw_probe"))

from pw_lib import pw_connect, ev  # noqa: E402
from e2_human_input import cdp_lock  # noqa: E402

DIAG_JS = r"""(() => {
  const sc = document.querySelector('.sessions-tab');
  const items = Array.from(document.querySelectorAll('[data-rfd-drag-handle-draggable-id]'))
    .map(e => e.getAttribute('data-rfd-drag-handle-draggable-id'));
  const divs = Array.from(document.querySelectorAll('div'))
    .filter(d => d.scrollHeight > d.clientHeight + 50)
    .slice(0, 10)
    .map(d => ({ cls: (d.className && d.className.toString() || '').slice(0, 70),
                 sh: d.scrollHeight, ch: d.clientHeight, st: d.scrollTop }));
  const target = 'session_1791276076861_ghaszxkfk';
  return {
    hasTab: !!sc,
    tab: sc ? { sh: sc.scrollHeight, ch: sc.clientHeight, st: sc.scrollTop,
                cls: (sc.className || '').toString().slice(0, 90) } : null,
    itemsN: items.length, items: items.slice(0, 30),
    hasTarget: items.includes(target),
    scrollers: divs,
  };
})()"""


async def main():
    async with cdp_lock("f19-e9-diag", expected_seconds=120):
        async with pw_connect() as w:
            page = w.page
            d = await ev(page, DIAG_JS)
            print(json.dumps(d, ensure_ascii=False, indent=1))
            # 尝试直接滚 .sessions-tab 到底并复查
            if d.get("hasTab"):
                r = await ev(page, (".sessions-tab.scrollTop = .sessions-tab.scrollHeight;"
                                    " ({st: .sessions-tab.scrollTop, sh: .sessions-tab.scrollHeight})")
                             .replace(".sessions-tab", "document.querySelector('.sessions-tab')"))
                print("after scroll:", json.dumps(r, ensure_ascii=False))
                await asyncio.sleep(1.2)
                d2 = await ev(page, DIAG_JS)
                print("post:", json.dumps({"itemsN": d2.get("itemsN"), "hasTarget": d2.get("hasTarget"),
                                           "tab": d2.get("tab")}, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
