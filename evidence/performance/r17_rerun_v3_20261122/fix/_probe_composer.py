# -*- coding: utf-8 -*-
"""Read-only probe of the composer's send/pause-area buttons (structural analog of the
pause control). Confirms whether the lucide svg is pointer-events:none and whether
elementFromPoint returns the button while the old svg-only predicate is false.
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
CDP_PORT = 9403
OUT = os.path.join(FIX, "pointer_composer_probe.json")

JS = r"""
(() => {
  const desc = (e) => {
    if (!e) return null;
    const tag = (e.tagName || '').toLowerCase();
    let cls = '';
    try { const c = e.getAttribute ? e.getAttribute('class') : null;
      if (c) { cls = (String(c).trim().split(/\s+/)[0]) || ''; } } catch (err) {}
    return cls ? (tag + '.' + cls) : tag;
  };
  const cs = (e) => { try { const s = getComputedStyle(e);
    return { pointer_events: s.pointerEvents, visibility: s.visibility, display: s.display }; }
    catch (err) { return null; } };
  const tas = Array.from(document.querySelectorAll('textarea'));
  let ta = tas.find(t => (t.getAttribute('placeholder') || '').includes('输入')) || tas[0] || null;
  if (!ta) return { ok: false, reason: 'no_textarea' };
  let box = ta.closest('form') || ta.parentElement;
  for (let i = 0; i < 8 && box && box.parentElement; i++) {
    if (box.querySelector && box.querySelector('button')) break;
    box = box.parentElement;
  }
  const buttons = box ? Array.from(box.querySelectorAll('button')) : [];
  const out = buttons.map((b) => {
    const svg = b.querySelector('svg');
    const br = b.getBoundingClientRect();
    const sr = svg ? svg.getBoundingClientRect() : null;
    let bTop = null, sTop = null;
    if (br.width > 0 && br.height > 0) {
      try { bTop = document.elementFromPoint(br.x + br.width / 2, br.y + br.height / 2); } catch (e) {}
    }
    if (sr && sr.width > 0 && sr.height > 0) {
      try { sTop = document.elementFromPoint(sr.x + sr.width / 2, sr.y + sr.height / 2); } catch (e) {}
    }
    return {
      button_tag: desc(b), aria: b.getAttribute('aria-label'),
      data_testid: b.getAttribute('data-testid'), disabled: !!b.disabled,
      svg_tag: svg ? desc(svg) : null,
      svg_pe: svg ? (cs(svg) || {}).pointer_events : null,
      button_pe: (cs(b) || {}).pointer_events,
      button_visibility: (cs(b) || {}).visibility,
      b_rect: { x: br.x, y: br.y, w: br.width, h: br.height },
      svg_rect: sr ? { x: sr.x, y: sr.y, w: sr.width, h: sr.height } : null,
      button_center_top: desc(bTop),
      svg_center_top: desc(sTop),
      svg_top_is_button: !!(sTop && sTop === b),
      svg_top_in_button: !!(sTop && (sTop === b || b.contains(sTop))),
      old_pred_svg_membership: !!(sTop && svg && (sTop === svg || svg.contains(sTop))),
      new_pred_clickable_contains: !!(sTop && (sTop === b || b.contains(sTop)
        || (sTop.closest && sTop.closest('button') === b))),
    };
  });
  return { ok: true, ta_placeholder: ta.getAttribute('placeholder'),
           textarea_present: true, n_buttons: buttons.length, buttons: out };
})()
"""


def port_up(p):
    s = socket.socket(); s.settimeout(2)
    try:
        s.connect(("127.0.0.1", p)); return True
    except OSError:
        return False
    finally:
        s.close()


async def run():
    sys.path.insert(0, PROBES)
    os.environ["R9_CDP_PORT"] = str(CDP_PORT)
    os.environ.setdefault("R9_VITE_PORT", "5243")
    import cdp_common as C
    async with C.Cdp() as cdp:
        facts = await cdp.eval(JS, timeout=10) or {}
        facts["page_url"] = (getattr(cdp, "page", None) or {}).get("url")
        return facts


def main():
    os.makedirs(FIX, exist_ok=True)
    res = {"cdp_port": CDP_PORT, "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "command": r"python test_reports\r17_rerun_v3_20261122\fix\_probe_composer.py"}
    if not (port_up(CDP_PORT) and port_up(5243)):
        res.update(blocked="BLOCKED(cdp_unavailable)")
    else:
        try:
            res["facts"] = asyncio.run(run())
        except Exception as exc:  # noqa: BLE001
            res.update(blocked="BLOCKED(probe_error)",
                       error="%s:%s" % (type(exc).__name__, str(exc)[:300]))
    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    print(json.dumps(res.get("facts") or res, ensure_ascii=False, indent=1))
    return 0 if not res.get("blocked") else 2


if __name__ == "__main__":
    raise SystemExit(main())
