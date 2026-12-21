# -*- coding: utf-8 -*-
"""F701-a read-only probe #2: dump the composer bottom-bar subtree with rects."""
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
  const bar = Array.from(document.querySelectorAll('#inputbar div')).find(el => {
    const r = el.getBoundingClientRect();
    return Math.abs(r.height - 40) < 1 && r.width > 600;
  });
  const dump = (el, depth) => {
    if (!el || depth > 4) return null;
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    return {
      tag: el.tagName, cls: String(el.getAttribute('class') || '').slice(0, 70),
      rect: [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)],
      disp: cs.display, pos: cs.position, pe: cs.pointerEvents, vis: cs.visibility, op: cs.opacity,
      text: String(el.childElementCount ? '' : (el.textContent || '')).slice(0, 30),
      kids: Array.from(el.children).map(k => dump(k, depth + 1)).filter(Boolean)
    };
  };
  const shell = document.querySelector('[data-testid="agent-session-inputbar-shell"]');
  const pause = document.querySelector('svg.lucide-circle-pause');
  const pauseBtn = pause ? pause.closest('button') : null;
  return {
    bar: dump(bar, 0),
    shell: dump(shell, 0),
    pauseBtn: pauseBtn ? dump(pauseBtn, 0) : null
  };
})()
"""


async def main() -> int:
    page = C.find_page(timeout=6)
    if not page:
        print(json.dumps({"ok": False, "reason": "no_page"}))
        return 2
    async with C.Cdp(page) as cdp:
        v = await cdp.eval(JS, timeout=8)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bar_now.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"ok": True, "value": v}, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"ok": True, "wrote": "bar_now.json"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
