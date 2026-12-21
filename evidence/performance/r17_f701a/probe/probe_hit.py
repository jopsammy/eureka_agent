# -*- coding: utf-8 -*-
"""F701-a read-only probe: what covers the composer pause button region on dev-77.

Read-only: no input dispatch, only Runtime.evaluate. Bounded.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys

ROOT = r"D:\eureka_agent"
sys.path.insert(0, os.path.join(ROOT, "test_reports", "f27", "r9", "probes"))
os.environ.setdefault("R9_CDP_PORT", "9410")
import cdp_common as C  # noqa: E402

JS = r"""
(() => {
  const pts = [[890,565],[875,565],[905,565],[890,555],[890,575]];
  const describe = (el) => {
    if (!el) return null;
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    return {
      tag: el.tagName,
      cls: String(el.getAttribute('class') || '').slice(0, 120),
      id: el.id || null,
      role: el.getAttribute('role'),
      dataTestid: el.getAttribute('data-testid'),
      rect: {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)},
      pos: cs.position, z: cs.zIndex, pe: cs.pointerEvents, op: cs.opacity,
      ov: cs.overflow, bg: cs.backgroundColor,
      text: String(el.innerText || '').slice(0, 40)
    };
  };
  const out = {points: [], pauseSelector: null, overlays: []};
  for (const [x,y] of pts) {
    out.points.push({x, y, stack: document.elementsFromPoint(x,y).slice(0,6).map(describe)});
  }
  const pause = document.querySelector('svg.lucide-circle-pause');
  out.pauseSelector = pause ? describe(pause) : null;
  // full-screen or large overlays with high z-index
  for (const el of document.body.querySelectorAll('div,section,aside')) {
    const cs = getComputedStyle(el);
    if ((cs.position === 'fixed' || cs.position === 'absolute') && (cs.zIndex !== 'auto') && Number(cs.zIndex) >= 10) {
      const r = el.getBoundingClientRect();
      if (r.width * r.height > 20000) {
        out.overlays.push(describe(el));
        if (out.overlays.length > 25) break;
      }
    }
  }
  out.viewport = {w: innerWidth, h: innerHeight, dpr: devicePixelRatio};
  return out;
})()
"""


async def main() -> int:
    page = C.find_page(timeout=6)
    if not page:
        print(json.dumps({"ok": False, "reason": "no_page"}))
        return 2
    async with C.Cdp(page) as cdp:
        v = await cdp.eval(JS, timeout=8)
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "hit_now.json"), "w", encoding="utf-8") as fh:
        json.dump({"ok": True, "value": v}, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"ok": True, "wrote": "hit_now.json"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
