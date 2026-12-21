# -*- coding: utf-8 -*-
"""R17-RERUN-V3 / WP-1 continuation — pointer-anchor predicate red-first + check.

Uses a harmless injected <button><svg style="pointer-events:none"> at the live #/agents
page (CDP 9403) to reproduce the observed product condition (15/40 visible lucide svgs
have pointer-events:none). Then:
  RED   : old svg-only predicate (`top is svg/descendant`) is falsy -> assert it true
          MUST raise AssertionError;
  GREEN : new clickable-ancestor predicate (`clk.contains(top)`) is true;
  PLUS  : rp.resolve_click_point() (the fixed code path) resolves the harmless svg.

Also py_compiles rp_v3/build_tree/stop_pilot and embeds the prior probe facts. Removes the
harmless element afterwards. No full sample run; no product state change.
"""
import asyncio
import json
import os
import py_compile
import socket
import sys
import time

ROOT = r"D:\eureka_agent"
HARNESS = os.path.join(ROOT, "test_reports", "r17", "_harness")
FIX = os.path.join(ROOT, "test_reports", "r17_rerun_v3_20261122", "fix")
PROBES = os.path.join(ROOT, "test_reports", "f27", "r9", "probes")
CDP_PORT = 9403
RED_JSON = os.path.join(FIX, "pointer_anchor_red_first.json")
CHECK_TXT = os.path.join(FIX, "pointer_anchor_check.txt")

sys.path.insert(0, HARNESS)
import rp_v3 as RP  # noqa: E402

INSTALL_JS = r"""
(() => {
  const old = document.getElementById('__rp_v3_anchor_probe');
  if (old) old.remove();
  const b = document.createElement('button');
  b.id = '__rp_v3_anchor_probe'; b.className = '__rp_v3_anchor_probe';
  b.style.cssText = 'position:fixed;left:300px;top:150px;width:48px;height:36px;'
    + 'z-index:2147483647;background:rgba(0,0,0,0.01);border:0;padding:0;';
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  s.id = '__rp_v3_anchor_probe_svg';
  s.setAttribute('class', 'lucide lucide-probe');
  s.setAttribute('width', '20'); s.setAttribute('height', '20');
  s.setAttribute('viewBox', '0 0 24 24');
  s.style.cssText = 'pointer-events:none;display:block;margin:8px auto 0;';
  const p = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  p.setAttribute('d', 'M4 4 L20 20'); p.setAttribute('stroke', 'black');
  s.appendChild(p); b.appendChild(s);
  (document.body || document.documentElement).appendChild(b);
  const br = b.getBoundingClientRect(), sr = s.getBoundingClientRect();
  return { ok: true, button_rect: { x: br.x, y: br.y, w: br.width, h: br.height },
           svg_rect: { x: sr.x, y: sr.y, w: sr.width, h: sr.height } };
})()
"""

PRED_JS = r"""
(() => {
  const desc = (e) => { if (!e) return null; const t = (e.tagName || '').toLowerCase();
    let c = ''; try { const x = e.getAttribute && e.getAttribute('class');
      if (x) c = (String(x).trim().split(/\s+/)[0]) || ''; } catch (_) {}
    return c ? (t + '.' + c) : t; };
  const b = document.getElementById('__rp_v3_anchor_probe');
  const s = document.getElementById('__rp_v3_anchor_probe_svg');
  if (!b || !s) return { ok: false, reason: 'harmless_missing' };
  let sp = 'auto'; try { sp = getComputedStyle(s).pointerEvents; } catch (_) {}
  const r = s.getBoundingClientRect();
  const x = Math.round((r.x + r.width / 2) * 100) / 100;
  const y = Math.round((r.y + r.height / 2) * 100) / 100;
  let top = null; try { top = document.elementFromPoint(x, y); } catch (_) {}
  const clk = s.closest('button') || s;
  const old_pred = !!(top && (top === s || s.contains(top)));
  const new_pred = !!(top && (top === clk || clk.contains(top)
    || (top.closest && top.closest('button') === clk)));
  return { ok: true, x: x, y: y, top: desc(top), svg_pointer_events: sp,
           clk: desc(clk), old_pred_svg_only: old_pred, new_pred_clickable: new_pred };
})()
"""

REMOVE_JS = r"""
(() => { const e = document.getElementById('__rp_v3_anchor_probe');
  if (e) e.remove(); return { ok: true }; })()
"""


def port_up(p):
    s = socket.socket(); s.settimeout(2)
    try:
        s.connect(("127.0.0.1", p)); return True
    except OSError:
        return False
    finally:
        s.close()


async def run_live():
    sys.path.insert(0, PROBES)
    os.environ["R9_CDP_PORT"] = str(CDP_PORT)
    os.environ.setdefault("R9_VITE_PORT", "5243")
    import cdp_common as C
    out = {}
    async with C.Cdp() as cdp:
        out["page_url"] = (getattr(cdp, "page", None) or {}).get("url")
        out["install"] = await cdp.eval(INSTALL_JS, timeout=8) or {}
        try:
            out["pred"] = await cdp.eval(PRED_JS, timeout=8) or {}
            out["resolve"] = await RP.resolve_click_point(
                cdp, "#__rp_v3_anchor_probe_svg")
        finally:
            out["remove"] = await cdp.eval(REMOVE_JS, timeout=6) or {}
    return out


def load_json(name):
    p = os.path.join(FIX, name)
    try:
        with open(p, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return None


def main():
    os.makedirs(FIX, exist_ok=True)
    comp = {}
    all_ok = True
    for f in (os.path.join(HARNESS, "rp_v3.py"),
              os.path.join(HARNESS, "build_tree_r17.py"),
              os.path.join(HARNESS, "stop_pilot_r17.py")):
        try:
            py_compile.compile(f, doraise=True)
            comp[os.path.basename(f)] = "OK"
        except Exception as exc:  # noqa: BLE001
            all_ok = False
            comp[os.path.basename(f)] = "FAIL:%s" % exc

    live = {}
    if port_up(CDP_PORT) and port_up(5243):
        try:
            live = asyncio.run(run_live())
        except Exception as exc:  # noqa: BLE001
            live = {"blocked": "BLOCKED(probe_error)",
                    "error": "%s:%s" % (type(exc).__name__, str(exc)[:300])}
    else:
        live = {"blocked": "BLOCKED(cdp_unavailable)"}

    pred = live.get("pred") or {}
    old_pred = bool(pred.get("old_pred_svg_only"))
    new_pred = bool(pred.get("new_pred_clickable"))

    red_text = ('assert old_pred_svg_only, "RED: old svg-only predicate must be non-falsy '
                '(elementFromPoint(x,y).closest(\'svg.lucide-*\') should be non-null)"')
    red_raised = False
    try:
        assert old_pred, "RED counterfactual: old svg-only predicate must be non-falsy"
    except AssertionError:
        red_raised = True
    green_text = ('assert new_pred_clickable, "GREEN: new clickable-ancestor predicate '
                  '(clk.contains(hitEl)) must be true"')
    green_passed = False
    try:
        assert new_pred, "GREEN: new clickable-ancestor predicate must be true"
        green_passed = True
    except AssertionError:
        green_passed = False

    probe_summary = (load_json("pointer_anchor_probe.json") or {}).get("summary") or {}
    overlay = (load_json("pointer_overlay_probe.json") or {}).get("facts") or {}
    grid = (load_json("pointer_grid_probe.json") or {}).get("facts") or {}

    red = {
        "note": "instrument-level pointer-anchor red-first; harmless target reproduces the "
                "observed product condition (lucide svg pointer-events:none). NOT a product verdict",
        "defect_context": {
            "symptom": "s1r5 pause real_click: ownRect present, hit=null, trusted_n=0, "
                       "reason=hit_not_in_anchor (old svg-only predicate)",
            "old_predicate": "elementFromPoint(x,y).closest('svg.lucide-circle-pause') != null",
            "new_predicate": "clk = el.closest('button') || el; "
                             "hitEl === clk || clk.contains(hitEl) || "
                             "hitEl.closest('button') === clk",
        },
        "red_assert": red_text,
        "green_assert": green_text,
        "red_raised": red_raised,
        "green_passed": green_passed,
        "pair_ok": bool(red_raised and green_passed),
        "predicate_facts": pred,
        "fixed_resolve_click_point": live.get("resolve"),
        "harmless_install": live.get("install"),
        "page_url": live.get("page_url"),
        "blocked": live.get("blocked"),
        "recompute_cmd": r"python test_reports\r17_rerun_v3_20261122\fix\_pointer_anchor_check.py",
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    with open(RED_JSON, "w", encoding="utf-8", newline="") as fh:
        json.dump(red, fh, ensure_ascii=False, indent=1)

    lines = []
    lines.append("R17-RERUN-V3 / WP-1 continuation — pointer anchor check")
    lines.append("=" * 64)
    lines.append("")
    lines.append("[1] py_compile (3 files)")
    for k, v in comp.items():
        lines.append("  %-24s %s" % (k, v))
    lines.append("  RESULT: %s" % ("ALL_OK" if all_ok else "FAILED"))
    lines.append("")
    lines.append("[2] harmless-target predicate probe (live #/agents)")
    lines.append("  page_url: %s" % live.get("page_url"))
    lines.append("  blocked: %s" % live.get("blocked"))
    lines.append("  svg_pointer_events: %s" % pred.get("svg_pointer_events"))
    lines.append("  elementFromPoint: %s (top_tag)" % pred.get("top"))
    lines.append("  clickable ancestor (clk): %s" % pred.get("clk"))
    lines.append("  OLD predicate (top is svg/descendant) : %s" % old_pred)
    lines.append("  NEW predicate (clk contains top)       : %s" % new_pred)
    lines.append("  fixed resolve_click_point: %s"
                 % json.dumps({k: (live.get("resolve") or {}).get(k)
                               for k in ("ok", "reason", "anchor_tag", "svg_tag",
                                         "ownRect", "clickRect", "hit", "probe")},
                              ensure_ascii=False))
    lines.append("")
    lines.append("[3] RED / GREEN")
    lines.append("  RED   : %s -> raised=%s" % (red_text, red_raised))
    lines.append("  GREEN : %s -> passed=%s" % (green_text, green_passed))
    lines.append("  pair_ok=%s" % red["pair_ok"])
    lines.append("")
    lines.append("[4] live product corroboration (facts only)")
    lines.append("  pointer_anchor_probe: n_visible=%s n_svg_pointer_events_none=%s "
                 "n_differential=%s"
                 % (probe_summary.get("n_visible"),
                    probe_summary.get("n_svg_pointer_events_none"),
                    probe_summary.get("n_differential_old_false_new_true")))
    lines.append("  overlay: panel_present=%s fs_toggle_present=%s fs_toggle_open=%s"
                 % (overlay.get("panel_present"), overlay.get("fs_toggle_present"),
                    ((overlay.get("fs_toggle_attrs") or {}).get("open"))))
    lines.append("  composer grid: any_button_hit=%s any_svg_hit=%s "
                 "(rightmost composer button fully covered by panel band in fullscreen)"
                 % (grid.get("any_button_hit"), grid.get("any_svg_hit")))
    lines.append("")
    lines.append("[5] fullscreen-exit fallback decision")
    lines.append("  ENABLED in stop_pilot root-stop (only when rec['fs_entered']) using")
    lines.append("  rp.toggle_cluster_compact(): ONE DOM view-toggle on [data-cluster-fs-toggle],")
    lines.append("  counts_for_user_path=false / non_kpi_view_toggle=true; bounded wait <=1.2s")
    lines.append("  for [data-label]<2, then re-real_click pause.")
    lines.append("  reason: with the cluster panel in fullscreen the panel covers the composer;")
    lines.append("  grid hit-test over the composer button returned 0 hit points (all top elements")
    lines.append("  were panel/overlay divs), and s1r5 had fs_entered=true at pause time.")
    lines.append("")
    lines.append("[6] boundary")
    lines.append("  No full sample run; G-P0 executed by the group. Instrument-level evidence only.")
    text = "\n".join(lines) + "\n"
    with open(CHECK_TXT, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(text)
    return 0 if (red["pair_ok"] and all_ok) else 2


if __name__ == "__main__":
    raise SystemExit(main())
