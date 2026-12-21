# -*- coding: utf-8 -*-
"""F701-a post-fix probe: panel geometry after HMR + cluster node rects vs cube svg rects."""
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
  const rr = (el) => { if (!el) return null; const r = el.getBoundingClientRect();
    return [Math.round(r.x*10)/10, Math.round(r.y*10)/10, Math.round(r.width*10)/10, Math.round(r.height*10)/10]; };
  const open = (() => { try { return sessionStorage.getItem('eureka.cluster.panel.open'); } catch (e) { return 'ERR'; } })();
  const panel = document.querySelector('[data-cluster-panel-pos]');
  const nodes = Array.from(document.querySelectorAll('[data-cluster-node]')).slice(0, 8).map((n) => {
    const r = n.getBoundingClientRect();
    const svg = n.querySelector('svg');
    const cx = r.x + r.width / 2, cy = r.y + r.height / 2;
    const hit = r.width ? document.elementFromPoint(cx, cy) : null;
    return {
      id: n.getAttribute('data-cluster-node'), rect: rr(n), zero: !(r.width > 0 && r.height > 0),
      svg: rr(svg),
      hitTag: hit ? hit.tagName : null,
      hitCls: hit ? String(hit.getAttribute('class') || '').slice(0, 60) : null,
      hitInAnchor: !!(hit && (hit === n || n.contains(hit))),
      styleW: n.style.width || null, styleH: n.style.height || null
    };
  });
  const pauseCover = document.elementsFromPoint(890, 565).slice(0, 4).map((e) => ({
    tag: e.tagName, cls: String(e.getAttribute('class') || '').slice(0, 70),
    ct: e.getAttribute('data-cluster-bottom-row') || e.getAttribute('data-cluster-panel-pos') || null }));
  return {open, panel: rr(panel), panelEl: panel ? String(panel.className).slice(0, 60) : null,
          nodes, pauseCover, nodeCount: document.querySelectorAll('[data-cluster-node]').length};
})()
"""


async def main() -> int:
    page = C.find_page(timeout=6)
    if not page:
        print(json.dumps({"ok": False, "reason": "no_page"}))
        return 2
    async with C.Cdp(page) as cdp:
        v = await cdp.eval(JS, timeout=8)
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "after_fix.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"ok": True, "value": v}, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"ok": True, "wrote": "after_fix.json"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
