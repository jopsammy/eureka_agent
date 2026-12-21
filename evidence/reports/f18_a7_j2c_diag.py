# -*- coding: utf-8 -*-
"""F18 A7 · J2c②-b FAIL 判别：点委派条目后 chat 区到底呈现了什么（只读徽章锚点是否漂移）。"""
import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "f16_live"))
sys.path.insert(0, os.path.join(HERE, "f16_live", "pw_probe"))

from e1_cdp_lib import connect_page  # noqa: E402
from f18_b2_lib import cdp_click_xy  # noqa: E402
from f18_b2c_common import FIRST_DELEG_ITEM_JS, TARGET, acquire_lock, dump_ev, ensure_target  # noqa: E402

DIAG_JS = r"""(() => {
  const hits = [];
  for (const el of document.querySelectorAll('body *')) {
    if (el.children.length === 0) {
      const t = (el.textContent || '').trim();
      if (t && (/只读|返回主会话|在委派区查看/.test(t))) {
        const r = el.getBoundingClientRect();
        hits.push({ tag: el.tagName, text: t.slice(0, 30), x: Math.round(r.x), y: Math.round(r.y),
                    visible: r.width > 0 && r.height > 0 });
      }
    }
  }
  const backs = Array.from(document.querySelectorAll('[title*="返回"]')).map(b => b.getAttribute('title'));
  return { hits: hits.slice(0, 15), backTitles: backs, activeTab: location.hash };
})()"""


async def run():
    ev = {"case": "a7_j2c_diag", "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    lock = await acquire_lock("f18_a7_j2c_diag", 60, wait=50)
    try:
        async with connect_page() as cdp:
            st0 = await ensure_target(cdp, fold_collapsed=False)
            ev["target_ready"] = bool(st0)
            if not st0:
                ev["verdict"] = "当前不可判定（目标未就位）"
                return
            ev["diag_before"] = await cdp.eval_js(DIAG_JS, timeout=10)
            item = await cdp.eval_js(FIRST_DELEG_ITEM_JS, timeout=10)
            ev["item"] = item
            if item and item.get("found"):
                await cdp_click_xy(cdp, item["x"], item["y"])
                await asyncio.sleep(2.5)
                ev["diag_after"] = await cdp.eval_js(DIAG_JS, timeout=10)
                ev["verdict"] = "done"
    finally:
        await lock.__aexit__(None, None, None)
    dump_ev("a7_j2c_diag", ev)
    print(json.dumps(ev, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.exit(asyncio.run(asyncio.wait_for(run(), timeout=75)))
