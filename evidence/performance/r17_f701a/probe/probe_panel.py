# -*- coding: utf-8 -*-
"""F701-a probe #3: cluster panel open-state + composer overlap (read-only + one UI toggle)."""
from __future__ import annotations

import asyncio
import json
import os
import sys

ROOT = r"D:\eureka_agent"
sys.path.insert(0, os.path.join(ROOT, "test_reports", "f27", "r9", "probes"))
os.environ.setdefault("R9_CDP_PORT", "9410")
import cdp_common as C  # noqa: E402

STATE_JS = r"""
(() => {
  const desc = (el) => {
    if (!el) return null;
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    return {tag: el.tagName, cls: String(el.getAttribute('class') || '').slice(0, 90),
      rect: [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)],
      pos: cs.position, z: cs.zIndex, pe: cs.pointerEvents,
      ct: el.getAttribute('data-cluster-tree-trigger') || el.getAttribute('data-cluster-panel-pos') || null,
      text: String(el.childElementCount ? '' : (el.textContent || '')).slice(0, 30)};
  };
  const open = (() => { try { return sessionStorage.getItem('eureka.cluster.panel.open'); } catch (e) { return 'ERR'; } })();
  const trigger = document.querySelector('[data-cluster-tree-trigger]');
  const panel = document.querySelector('[data-cluster-panel-pos]');
  const stack = document.elementsFromPoint(890, 565).slice(0, 8).map(desc);
  return {open, trigger: desc(trigger), panel: desc(panel), stack,
          viewport: {w: innerWidth, h: innerHeight}};
})()
"""


async def main() -> int:
    page = C.find_page(timeout=6)
    if not page:
        print(json.dumps({"ok": False, "reason": "no_page"}))
        return 2
    async with C.Cdp(page) as cdp:
        before = await cdp.eval(STATE_JS, timeout=8)
        out = {"before": before}
        # open the panel if the trigger exists and the panel is closed
        r = await cdp.eval(
            r"""(() => { const t=document.querySelector('[data-cluster-tree-trigger]');
                if(!t) return {ok:false,reason:'no_trigger'};
                t.click(); return {ok:true, state:t.getAttribute('data-cluster-tree-trigger')}; })()""",
            timeout=6)
        out["toggle"] = r
        await asyncio.sleep(0.7)
        out["after"] = await cdp.eval(STATE_JS, timeout=8)
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "panel_overlap.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"ok": True, "wrote": "panel_overlap.json"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
