# -*- coding: utf-8 -*-
"""F18 B2c · 委派区几何解剖：DelegatedList 盒位置 / 外层滚动链 / 外滚后末条与 fold 可达性。"""
import asyncio
import base64
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "f16_live"))

from e1_cdp_lib import connect_page, log  # noqa: E402
from e2_human_input import cdp_lock  # noqa: E402
from f18_b2c_common import TARGET, acquire_lock, ensure_target, switch_js  # noqa: E402

GEOM_JS = r"""(() => {
  const sec = document.querySelector('[data-testid="delegated-section"]');
  if (!sec) return { found: false };
  const sr = sec.getBoundingClientRect();
  let list = null;
  for (const el of sec.querySelectorAll('div')) {
    if (el.scrollHeight > el.clientHeight + 10 && el.clientHeight > 30) { list = el; break; }
  }
  const lr = list ? list.getBoundingClientRect() : null;
  // 外层滚动链：从 section 向上找可滚动祖先
  const chain = [];
  let node = sec.parentElement;
  for (let i = 0; i < 8 && node; i++) {
    chain.push({ tag: node.tagName, cls: (node.className || '').toString().slice(0, 60),
                 sh: node.scrollHeight, ch: node.clientHeight, st: node.scrollTop,
                 scrollable: node.scrollHeight > node.clientHeight + 10,
                 overflowY: getComputedStyle(node).overflowY,
                 rect: (r => ({ top: Math.round(r.top), bottom: Math.round(r.bottom) }))(node.getBoundingClientRect()) });
    node = node.parentElement;
  }
  const roles = sec.querySelectorAll('[data-delegation-key]');
  const last = roles.length ? roles[roles.length - 1].getBoundingClientRect() : null;
  const fold = sec.querySelector('[data-delegation-fold-key]');
  const fr = fold ? fold.getBoundingClientRect() : null;
  return { found: true, vh: innerHeight,
           secRect: { top: Math.round(sr.top), bottom: Math.round(sr.bottom), h: Math.round(sr.height) },
           listRect: list ? { top: Math.round(lr.top), bottom: Math.round(lr.bottom), h: Math.round(lr.height),
                              sh: list.scrollHeight, ch: list.clientHeight, st: list.scrollTop } : null,
           lastRect: last ? { top: Math.round(last.top), bottom: Math.round(last.bottom) } : null,
           foldRect: fold ? { top: Math.round(fr.top), bottom: Math.round(fr.bottom),
                              x: Math.round(fr.x + fr.width / 2), y: Math.round(fr.y + fr.height / 2),
                              text: (fold.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 30) } : null,
           chain };
})()"""

SCROLL_OUTER_JS = r"""(() => {
  const sec = document.querySelector('[data-testid="delegated-section"]');
  if (!sec) return { scrolled: false };
  let node = sec.parentElement, target = null;
  for (let i = 0; i < 8 && node; i++) {
    if (node.scrollHeight > node.clientHeight + 10) { target = node; break; }
    node = node.parentElement;
  }
  if (!target) return { scrolled: false, reason: 'no outer scroller' };
  const before = target.scrollTop;
  target.scrollTop = target.scrollHeight;
  target.dispatchEvent(new Event('scroll', { bubbles: true }));
  return { scrolled: true, delta: target.scrollTop - before, st: target.scrollTop,
           sh: target.scrollHeight, ch: target.clientHeight };
})()"""


async def main():
    ev = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "case": "geom_anatomy", "target": TARGET}
    try:
        lock = await acquire_lock("f18_b2c_geom", 90, wait=75)
    except Exception:
        ev["verdict"] = "当前不可判定（锁争用 >75s：F20 支线持锁）"
        with open(os.path.join(HERE, "f18_b2c_geom.json"), "w", encoding="utf-8") as f:
            json.dump(ev, f, ensure_ascii=False, indent=1)
        print(json.dumps(ev, ensure_ascii=False, indent=1))
        return
    try:
        async with connect_page() as cdp:
            st0 = await ensure_target(cdp, fold_collapsed=True)
            ev["target_ready"] = bool(st0)
            if not st0:
                ev["verdict"] = "当前不可判定（目标未就位）"
            else:
                ev["before"] = await cdp.eval_js(GEOM_JS)
                ev["outer_scroll"] = await cdp.eval_js(SCROLL_OUTER_JS)
                await asyncio.sleep(0.6)
                ev["after_outer"] = await cdp.eval_js(GEOM_JS)
                shot = await cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 60}, timeout=12)
                with open(os.path.join(HERE, "f18_b2c_geom.jpg"), "wb") as f:
                    f.write(base64.b64decode(shot["data"]))
                ev["shot"] = "f18_b2c_geom.jpg"
                ev["verdict"] = "done"
    finally:
        await lock.__aexit__(None, None, None)
    with open(os.path.join(HERE, "f18_b2c_geom.json"), "w", encoding="utf-8") as f:
        json.dump(ev, f, ensure_ascii=False, indent=1)
    print(json.dumps(ev, ensure_ascii=False, indent=1))


asyncio.run(main())
