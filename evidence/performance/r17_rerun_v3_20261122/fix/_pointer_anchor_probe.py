# -*- coding: utf-8 -*-
"""R17-RERUN-V3 / WP-1 continuation — read-only pointer-anchor evidence probe.

Connects to dev-70 CDP (9403) and, on the live #/agents page, inspects a button-svg
(prefers the pause svg if present) to measure:
  * pointer-events / visibility of svg and its button;
  * elementFromPoint at the svg centre -> top element / whether it is the button or a
    descendant (i.e. whether old svg-only `closest('svg...')` predicate is too strict);
  * elementsFromPoint top-5 (overlay/occlusion check);
  * old predicate vs new clickable-ancestor predicate.

Read-only: only reads computed styles + hit-testing; never clicks, never writes product
state. Writes fix/pointer_anchor_probe.json.
"""
import asyncio
import json
import os
import socket
import sys
import time

ROOT = r"D:\eureka_agent"
FIX = os.path.join(ROOT, "test_reports", "r17_rerun_v3_20261122", "fix")
PROBES = os.path.join(ROOT, "test_reports", "f27", "r9", "probes")
CDP_PORT = int(os.environ.get("R9_CDP_PORT", "9403"))
OUT = os.path.join(FIX, "pointer_anchor_probe.json")

PROBE_JS = r"""
(() => {
  const desc = (e) => {
    if (!e) return null;
    const tag = (e.tagName || '').toLowerCase();
    let cls = '';
    try {
      const c = e.getAttribute ? e.getAttribute('class') : null;
      if (c) { const parts = String(c).trim().split(/\s+/); cls = parts[0] || ''; }
    } catch (err) {}
    return cls ? (tag + '.' + cls) : tag;
  };
  const cs = (e) => {
    if (!e) return null;
    try {
      const s = getComputedStyle(e);
      return { pointer_events: s.pointerEvents, visibility: s.visibility,
               display: s.display, opacity: s.opacity };
    } catch (err) { return null; }
  };
  const pauseSvg = document.querySelector('svg.lucide-circle-pause');
  const svgs = Array.from(document.querySelectorAll('svg[class*="lucide"]')).slice(0, 40);
  const candidates = [];
  for (const svg of svgs) {
    const btn = svg.closest('button');
    const r = svg.getBoundingClientRect();
    const cand = {
      svg_tag: desc(svg), button_tag: desc(btn),
      is_pause: !!(pauseSvg && svg === pauseSvg),
      w: Math.round(r.width * 100) / 100, h: Math.round(r.height * 100) / 100,
      visible: (r.width > 0 && r.height > 0),
      svg_style: cs(svg), button_style: cs(btn),
    };
    if (cand.visible) {
      const x = Math.round((r.x + r.width / 2) * 100) / 100;
      const y = Math.round((r.y + r.height / 2) * 100) / 100;
      let top = null;
      try { top = document.elementFromPoint(x, y); } catch (err) {}
      const clk = btn || svg;
      let items = [];
      try {
        items = (document.elementsFromPoint ? document.elementsFromPoint(x, y) : [])
          .slice(0, 3).map(desc);
      } catch (err) {}
      const topInBtn = !!(top && btn && (top === btn || btn.contains(top)));
      const topInSvg = !!(top && (top === svg || svg.contains(top)));
      const newPred = !!(top && clk && (top === clk || clk.contains(top)
        || (top.closest && top.closest('button') === clk)));
      cand.point = { x: x, y: y };
      cand.top_tag = desc(top);
      cand.top_is_button = !!(top && top === btn);
      cand.top_in_button = topInBtn;
      cand.top_in_svg = topInSvg;
      cand.top_closest_button_tag = (top && top.closest && top.closest('button'))
        ? desc(top.closest('button')) : null;
      cand.old_pred_svg_membership = topInSvg;
      cand.new_pred_clickable_contains = newPred;
      cand.differential = (newPred && !topInSvg);  // new accepts, old rejects
      cand.elements_from_point = items;
      cand.occluded_suspect = !!(top && !topInBtn && !topInSvg);
    }
    candidates.push(cand);
  }
  return {
    ok: true,
    has_pause: !!pauseSvg,
    fs_toggle_present: !!document.querySelector('[data-cluster-fs-toggle]'),
    visibility_state: document.visibilityState, has_focus: document.hasFocus(),
    n_lucide_svgs: svgs.length,
    candidates: candidates,
  };
})()
"""


def port_up(port, timeout=2.0):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        s.connect(("127.0.0.1", port))
        return True
    except OSError:
        return False
    finally:
        s.close()


async def run_probe():
    if PROBES not in sys.path:
        sys.path.insert(0, PROBES)
    os.environ["R9_CDP_PORT"] = str(CDP_PORT)
    os.environ.setdefault("R9_VITE_PORT", str(5173 + (CDP_PORT - 9333)))
    import cdp_common as C  # noqa: E402
    async with C.Cdp() as cdp:
        facts = await cdp.eval(PROBE_JS, timeout=10) or {}
        facts["page_url"] = (getattr(cdp, "page", None) or {}).get("url")
        return facts


def main():
    os.makedirs(FIX, exist_ok=True)
    cmd = r"python test_reports\r17_rerun_v3_20261122\fix\_pointer_anchor_probe.py"
    res = {"command": cmd, "cdp_port": CDP_PORT, "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
    if not (port_up(CDP_PORT) and port_up(5243)):
        res.update(blocked="BLOCKED(cdp_unavailable)", cdp_up=False, vite_up=False)
        with open(OUT, "w", encoding="utf-8", newline="") as fh:
            json.dump(res, fh, ensure_ascii=False, indent=1)
        print(json.dumps(res, ensure_ascii=False))
        return 2
    try:
        facts = asyncio.run(run_probe())
        res.update(blocked=None, facts=facts)
    except Exception as exc:  # noqa: BLE001
        res.update(blocked="BLOCKED(probe_error)",
                   error="%s:%s" % (type(exc).__name__, str(exc)[:300]))
    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    f = res.get("facts") or {}
    cands = f.get("candidates") or []
    vis = [c for c in cands if c.get("visible")]
    diff = [c for c in vis if c.get("differential")]
    pe_none = [c for c in vis if (c.get("svg_style") or {}).get("pointer_events") == "none"]
    occl = [c for c in vis if c.get("occluded_suspect")]
    pause_c = [c for c in cands if c.get("is_pause")]
    too_strict_proven = any(
        (c.get("svg_style") or {}).get("pointer_events") == "none"
        and (c.get("top_in_button") or c.get("top_is_button")) for c in vis)

    def brief(c):
        return {
            "svg_tag": c.get("svg_tag"), "button_tag": c.get("button_tag"),
            "svg_pointer_events": (c.get("svg_style") or {}).get("pointer_events"),
            "button_visibility": (c.get("button_style") or {}).get("visibility"),
            "top_tag": c.get("top_tag"), "top_is_button": c.get("top_is_button"),
            "top_in_button": c.get("top_in_button"), "top_in_svg": c.get("top_in_svg"),
            "old_pred_svg_membership": c.get("old_pred_svg_membership"),
            "new_pred_clickable_contains": c.get("new_pred_clickable_contains"),
            "differential": c.get("differential"), "occluded_suspect": c.get("occluded_suspect"),
        }

    summary = {
        "blocked": res.get("blocked"),
        "page_url": f.get("page_url"),
        "has_pause": f.get("has_pause"),
        "fs_toggle_present": f.get("fs_toggle_present"),
        "n_lucide_svgs": f.get("n_lucide_svgs"),
        "n_visible": len(vis),
        "n_svg_pointer_events_none": len(pe_none),
        "n_differential_old_false_new_true": len(diff),
        "n_occluded_suspect": len(occl),
        "predicate_too_strict_proven_by_pe_none_and_top_in_button": too_strict_proven,
        "pause_candidates": pause_c,
        "differential_examples": [brief(c) for c in diff[:6]],
        "svg_pointer_events_none_examples": [brief(c) for c in pe_none[:6]],
        "occluded_examples": [brief(c) for c in occl[:6]],
        "all_candidates_brief": [brief(c) for c in cands[:15]],
    }
    res["summary"] = summary
    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
