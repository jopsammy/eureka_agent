# -*- coding: utf-8 -*-
"""rp_v3 -- R17-RERUN-V3 thin REAL-POINTER click arm (semantic = frozen v1).

Why this module exists
----------------------
The old R17 KPI path used `element.click()` / `b.click()` (a DOM `.click()`, which
produces `isTrusted=false` events). That is NOT a real user pointer and was ruled a
methodology error (human decision, R17-RERUN-V3). This module provides a thin,
self-contained real-pointer arm built on CDP `Input.dispatchMouseEvent`
(mouseMoved -> mousePressed(left,clickCount=1) -> mouseReleased(left,clickCount=1)),
with an in-page capture listener installed BEFORE the dispatch so `isTrusted` can be
observed. Its behaviour mirrors the frozen reference
`test_reports/r17_add_r17/_harness/r17add_lib.py` (ptr_install / ptr_read /
resolve_click_point / _dispatch_click / real_pointer_click / dom_click_arm) but is
not wired to dev-77 (no `r17f_lib` import; ports come from the caller's CDP object).

Contracts (do not merge):
  * real_click()      -> pointer_mode="real"; counts as the USER path.
  * dom_click_contrast() -> pointer_mode="dom_click"; counts_for_user_path=False.
  * A real_click PASS requires trusted_n >= 2 AND hit.inAnchor. When trusted evidence
    is missing it is UNDECIDABLE; when the hit is not inside the anchor it is FAIL.
    It NEVER falls back to a DOM click.

Discipline: read-only on the running dev instance; caller owns the CDP connection and
instance lifetime. No product / kernel / bridge code is touched here.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys

# ---------------------------------------------------------------- selectors
PAUSE_SEL = 'svg.lucide-circle-pause'
PAUSE_FALLBACKS = [
    '[data-testid*="pause"]',
    'button[aria-label*="暂停"]',
    'button[aria-label*="Pause"]',
]

HARMLESS_ID = '__rp_v3_harmless'
HARMLESS_SEL = '#' + HARMLESS_ID


# ---------------------------------------------------------------- CDP page cache
# Motivation: the dev-70 Electron DevTools HTTP face (/json/version, /json/list) can wedge
# while the page WS channel is still usable. cdp_common.Cdp() calls find_page() (HTTP) in
# its constructor, so every sample re-hits /json. This cache lets callers persist ONE page
# dict during a healthy window and then open Cdp(page=cached) using the WS only.
_HERE = os.path.dirname(os.path.abspath(__file__))
_DEFAULT_CACHE = os.path.abspath(os.path.join(
    _HERE, "..", "..", "r17_rerun_v3_20261122", "_harness", "verify",
    "cdp_page_cache.json"))
# env R17_CDP_CACHE overrides the location (read at import; contract-stable).
CACHE_PATH = os.environ.get("R17_CDP_CACHE") or _DEFAULT_CACHE

_CDP_MOD = None


def _cdp_common():
    """Lazily import the frozen cdp_common (read-only; never edited here)."""
    global _CDP_MOD
    if _CDP_MOD is None:
        probes = os.path.abspath(os.path.join(_HERE, "..", "..", "f27", "r9", "probes"))
        if probes not in sys.path:
            sys.path.insert(0, probes)
        import cdp_common as C  # noqa: F401
        _CDP_MOD = C
    return _CDP_MOD


def _invalidate_cache():
    try:
        if os.path.isfile(CACHE_PATH):
            os.remove(CACHE_PATH)
            return True
    except OSError:
        pass
    return False


def cache_page_from_json(port=None, url_substr="#/agents"):
    """Read DevTools HTTP `/json/list` ONCE (healthy window) and persist the selected page
    dict (incl. `webSocketDebuggerUrl`) to CACHE_PATH. Never raises.

    Returns {ok, path, id, url, ws} on success; {ok:false, reason} otherwise.
    """
    import urllib.request
    out = {"ok": False, "path": CACHE_PATH, "reason": ""}
    try:
        p = int(port or os.environ.get("R9_CDP_PORT") or 9333)
    except (TypeError, ValueError):
        p = 9333
    url = "http://127.0.0.1:%d/json/list" % p
    try:
        with urllib.request.urlopen(url, timeout=5.0) as resp:
            raw = resp.read().decode("utf-8", "replace")
        pages = json.loads(raw)
    except Exception as exc:  # noqa: BLE001
        out["reason"] = "http_error:%s:%s" % (type(exc).__name__, str(exc)[:140])
        return out
    if not isinstance(pages, list):
        out["reason"] = "bad_json_not_list"
        return out
    cands = [x for x in pages if isinstance(x, dict)
             and x.get("type") == "page" and x.get("webSocketDebuggerUrl")]
    chosen = None
    if url_substr:
        chosen = next((x for x in cands
                       if url_substr in str(x.get("url") or "")), None)
    if chosen is None and cands:
        chosen = cands[0]
    if chosen is None:
        out["reason"] = "no_matching_page"
        out["pages"] = [str(x.get("url") or "")[:120] for x in pages if isinstance(x, dict)]
        return out
    try:
        os.makedirs(os.path.dirname(CACHE_PATH), exist_ok=True)
        with open(CACHE_PATH, "w", encoding="utf-8", newline="") as fh:
            json.dump(chosen, fh, ensure_ascii=False, indent=1)
    except OSError as exc:
        out["reason"] = "cache_write_error:%s" % str(exc)[:140]
        return out
    out.update(ok=True, id=chosen.get("id"), url=chosen.get("url"),
               ws=chosen.get("webSocketDebuggerUrl"), port=p)
    return out


def cached_page():
    """Return the cached page dict iff it carries `webSocketDebuggerUrl`; else None.
    Does NOT touch HTTP (no `/json`); validation is structural only."""
    try:
        with open(CACHE_PATH, "r", encoding="utf-8") as fh:
            d = json.load(fh)
    except Exception:  # noqa: BLE001
        return None
    if isinstance(d, dict) and d.get("webSocketDebuggerUrl"):
        return d
    return None


def open_cdp():
    """Return C.Cdp(page=cached_page()) when a cache exists (WS-only bypass); else
    C.Cdp() (legacy /json behaviour, unchanged).

    Cache invalidation: if the cached-page connect raises inside `async with`, the cache
    file is deleted and the exception is re-raised to the caller (caller decides whether
    to re-cache or restart). Construction itself does not connect.
    """
    C = _cdp_common()
    page = cached_page()
    if page is None:
        return C.Cdp()

    class _CachedCdp(C.Cdp):
        async def __aenter__(self):
            try:
                return await super().__aenter__()
            except Exception:
                _invalidate_cache()
                raise

    return _CachedCdp(page=page)


# ---------------------------------------------------------------- in-page JS
_PTR_INSTALL_JS = r"""
(() => {
  try {
    if (window.__rp_v3_off) { try { window.__rp_v3_off(); } catch (e) {} }
    window.__rp_v3_ptr = [];
    const SEL = %s;
    const CLK_SEL = %s;
    const rec = (type) => (e) => {
      try {
        if (window.__rp_v3_ptr.length >= 120) return;
        const el = e.target;
        const inTarget = !!(el && el.closest
          && ((SEL && el.closest(SEL)) || (CLK_SEL && el.closest(CLK_SEL))));
        window.__rp_v3_ptr.push({
          type: type,
          isTrusted: e.isTrusted === true,
          tag: el && el.tagName ? el.tagName : null,
          cls: el && el.getAttribute ? String(el.getAttribute('class') || '').slice(0, 60) : null,
          inTarget: !!inTarget,
          x: Math.round(e.clientX || 0),
          y: Math.round(e.clientY || 0),
          t: performance.timeOrigin + e.timeStamp
        });
      } catch (err) {}
    };
    const pd = rec('pointerdown'), cl = rec('click');
    document.addEventListener('pointerdown', pd, true);
    document.addEventListener('click', cl, true);
    window.__rp_v3_off = () => {
      document.removeEventListener('pointerdown', pd, true);
      document.removeEventListener('click', cl, true);
    };
    return { ok: true, timeOrigin: performance.timeOrigin };
  } catch (e) { return { ok: false, error: String(e && e.message || e) }; }
})()
"""

_PTR_READ_JS = r"""
(() => {
  try {
    return { ok: true, n: (window.__rp_v3_ptr || []).length,
             items: (window.__rp_v3_ptr || []).slice(),
             timeOrigin: performance.timeOrigin };
  } catch (e) { return { ok: false, error: String(e && e.message || e) }; }
})()
"""

_RESOLVE_JS = r"""
(() => {
  const SEL = %s;
  const CLK_SEL = %s;
  const el = document.querySelector(SEL);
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
    try { const s = getComputedStyle(e);
      return { pointer_events: s.pointerEvents, visibility: s.visibility,
               display: s.display }; } catch (err) { return null; }
  };
  if (!el) {
    return { ok: false, reason: 'anchor_not_found', selector: SEL,
             clickable_sel: CLK_SEL, ownRect: null, hit: null, point: null };
  }
  // Hit-test against the nearest CLICKABLE ancestor (default `button`). A decorative
  // lucide <svg> often has `pointer-events:none`, so elementFromPoint at the svg centre
  // returns the enclosing button; the old svg-only `closest()` predicate wrongly rejects
  // that. `clk` is the clickable ancestor (or the anchor itself when there is none).
  const clk = (el.closest && el.closest(CLK_SEL)) || el;
  const ar = el.getBoundingClientRect();
  const ownRect = { x: ar.x, y: ar.y, w: ar.width, h: ar.height };
  let clickRect = null;
  try { const cr = clk.getBoundingClientRect();
    clickRect = { x: cr.x, y: cr.y, w: cr.width, h: cr.height }; } catch (err) {}
  const inClickable = (e) => !!(e && clk && (e === clk || clk.contains(e)
    || (e.closest && e.closest(CLK_SEL) === clk)));
  // Candidates: clickable ancestor + anchor + their descendants (so a point on the
  // button (or a sibling span inside it) can be found even when the svg centre is covered).
  const cands = [clk, el]
    .concat(Array.from(el.querySelectorAll('*')))
    .concat(Array.from(clk.querySelectorAll('*')));
  const seen = new Set();
  const fracs = [[0.5, 0.5], [0.5, 0.3], [0.5, 0.7], [0.3, 0.5], [0.7, 0.5],
                 [0.5, 0.12], [0.5, 0.88], [0.2, 0.3], [0.8, 0.3]];
  let lastTop = null;
  for (const c of cands) {
    let cr;
    try { cr = c.getBoundingClientRect(); } catch (err) { continue; }
    if (!(cr && cr.width > 0 && cr.height > 0)) continue;
    for (const f of fracs) {
      const x = Math.round((cr.x + cr.width * f[0]) * 100) / 100;
      const y = Math.round((cr.y + cr.height * f[1]) * 100) / 100;
      const key = x + ',' + y;
      if (seen.has(key)) continue;
      seen.add(key);
      let hitEl = null;
      try { hitEl = document.elementFromPoint(x, y); } catch (err) {}
      if (hitEl) lastTop = hitEl;
      if (hitEl && inClickable(hitEl)) {
        return { ok: true, selector: SEL, clickable_sel: CLK_SEL,
                 ownRect: ownRect, clickRect: clickRect,
                 point: { x: x, y: y },
                 hit: { x: x, y: y, inAnchor: true, top_tag: desc(hitEl) },
                 anchor_tag: desc(clk), svg_tag: desc(el) };
      }
    }
  }
  let efp = [];
  try {
    efp = (document.elementsFromPoint
      ? document.elementsFromPoint(ar.x + ar.width / 2, ar.y + ar.height / 2) : [])
      .slice(0, 5).map(desc);
  } catch (err) {}
  return { ok: false, reason: 'no_hit_in_anchor', selector: SEL, clickable_sel: CLK_SEL,
           ownRect: ownRect, clickRect: clickRect, hit: null, point: null,
           anchor_tag: desc(clk), svg_tag: desc(el),
           probe: { elements_from_point: efp,
                    svg_pointer_events: (cs(el) || {}).pointer_events,
                    clickable_pointer_events: (cs(clk) || {}).pointer_events,
                    last_top_tag: desc(lastTop) } };
})()
"""

# Read-only view toggle: exit cluster fullscreen back to compact so the composer (and its
# pause control) is not covered. This is the ONLY DOM click allowed on the root-stop path
# and is a non-KPI view toggle (counts_for_user_path=false / non_kpi_view_toggle=true).
_TOGGLE_COMPACT_JS = r"""
(() => {
  const t = document.querySelector('[data-cluster-fs-toggle]');
  if (!t) return { ok: false, reason: 'no_fs_toggle' };
  const labelsBefore = document.querySelectorAll('[data-label]').length;
  try { t.click(); } catch (e) { return { ok: false, reason: String(e && e.message || e) }; }
  return { ok: true, clicked: true, labels_before: labelsBefore };
})()
"""

_LABEL_COUNT_JS = r"""(() => document.querySelectorAll('[data-label]').length)()"""

# Full view-state snapshot: toggle text/title, panel rect, labels/nodes, and (when the
# pause exists) its hit-test reachability. Used by ensure_cluster_compact().
_STATE_JS = r"""
(() => {
  const desc = (e) => {
    if (!e) return null;
    const t = (e.tagName || '').toLowerCase();
    let c = '';
    try { const x = e.getAttribute && e.getAttribute('class');
      if (x) c = (String(x).trim().split(/\s+/)[0]) || ''; } catch (_) {}
    return c ? (t + '.' + c) : t;
  };
  const rct = (e) => { if (!e) return null; const r = e.getBoundingClientRect();
    return { x: r.x, y: r.y, w: r.width, h: r.height, bottom: r.bottom }; };
  const t = document.querySelector('[data-cluster-fs-toggle]');
  const p = document.querySelector('[data-cluster-panel-root]');
  const labels = document.querySelectorAll('[data-label]').length;
  const nodes = document.querySelectorAll(
    '[data-cluster-node],[data-cluster-render-node]').length;
  const pr = rct(p);
  const vw = window.innerWidth, vh = window.innerHeight;
  const covers = !!(pr && pr.w >= vw - 2 && pr.h >= vh - 2 && pr.x <= 1 && pr.y <= 1);
  const text = t ? String(t.textContent || '').trim() : null;
  const title = t ? (t.getAttribute('title') || null) : null;
  const pauseSvg = document.querySelector('svg.lucide-circle-pause');
  let pause = { present: false };
  if (pauseSvg) {
    const btn = pauseSvg.closest('button') || pauseSvg;
    const sr = rct(pauseSvg);
    let top = null;
    try { top = document.elementFromPoint(sr.x + sr.w / 2, sr.y + sr.h / 2); } catch (_) {}
    pause = { present: true, rect: sr, button: desc(btn), top_tag: desc(top),
              hittable: !!(top && (top === btn || btn.contains(top))),
              svg_pointer_events: (getComputedStyle(pauseSvg) || {}).pointerEvents };
  }
  return { ok: true, has_toggle: !!t, toggle_text: text, toggle_title: title,
           panel_present: !!p, panel_rect: pr, panel_covers_viewport: covers,
           labels: labels, nodes: nodes, vw: vw, vh: vh, pause: pause };
})()
"""

_DOM_CLICK_JS = r"""
(() => {
  const SEL = %s;
  const e = document.querySelector(SEL);
  if (!e) return { ok: false, reason: 'not_found', selector: SEL };
  const r = e.getBoundingClientRect();
  try {
    const t = performance.timeOrigin + performance.now();
    e.click();
    return { ok: true, t_dom: t, ownRect: { x: r.x, y: r.y, w: r.width, h: r.height } };
  } catch (x) { return { ok: false, reason: String(x && x.message || x) }; }
})()
"""

_HARMLESS_INSTALL_JS = r"""
(() => {
  try {
    const old = document.getElementById('__rp_v3_harmless');
    if (old) old.remove();
    const d = document.createElement('div');
    d.id = '__rp_v3_harmless';
    d.className = '__rp_v3_harmless';
    d.style.cssText = 'position:fixed;left:2px;top:2px;width:6px;height:6px;'
      + 'z-index:2147483647;background:rgba(0,0,0,0);pointer-events:auto;';
    (document.body || document.documentElement).appendChild(d);
    const r = d.getBoundingClientRect();
    return { ok: true, selector: '#__rp_v3_harmless',
             rect: { x: r.x, y: r.y, w: r.width, h: r.height } };
  } catch (e) { return { ok: false, error: String(e && e.message || e) }; }
})()
"""

_HARMLESS_REMOVE_JS = r"""
(() => {
  try {
    const d = document.getElementById('__rp_v3_harmless');
    if (d) d.remove();
    return { ok: true };
  } catch (e) { return { ok: false, error: String(e && e.message || e) }; }
})()
"""


# ---------------------------------------------------------------- primitives
async def ptr_install(cdp, selector: str, clickable_sel: str = "button",
                      wait_ms: float = 0.15) -> dict:
    """Install a trusted-event capture listener bound to `selector`, then park the
    virtual cursor at (2,2) and let the live page settle.

    `inTarget` accepts an event whose target is inside the anchor OR inside the nearest
    `clickable_sel` ancestor (default `button`): a decorative lucide <svg> with
    `pointer-events:none` reports the enclosing button as the event target.

    `wait_ms` is the settle window in SECONDS (default 0.15s ~= 150ms).
    """
    r = await cdp.eval(
        _PTR_INSTALL_JS % (json.dumps(selector), json.dumps(clickable_sel)),
        timeout=6) or {}
    try:
        await cdp.cmd("Input.dispatchMouseEvent",
                      {"type": "mouseMoved", "x": 2, "y": 2, "button": "none",
                       "clickCount": 0}, timeout=6)
        await asyncio.sleep(max(0.0, float(wait_ms)))
    except Exception:  # noqa: BLE001
        pass
    return r


async def ptr_read(cdp) -> dict:
    r = await cdp.eval(_PTR_READ_JS, timeout=6) or {}
    return {"ok": bool(r.get("ok")), "n": int(r.get("n") or 0),
            "items": r.get("items") or [], "timeOrigin": r.get("timeOrigin")}


async def resolve_click_point(cdp, selector: str,
                             clickable_sel: str = "button") -> dict:
    """Anchor ownRect + a hit point that lands inside the nearest clickable ancestor.

    `clk = el.closest(clickable_sel) || el`. Walks `clk`, the anchor and their visible
    descendants; returns the first point whose topmost element is `clk`, a descendant of
    `clk`, or has `closest(clickable_sel) === clk` (`hit.inAnchor`). This accepts the
    real pointer target (the button) when a decorative svg is `pointer-events:none`.
    On failure `hit` is null and `probe` carries elementsFromPoint + pointer-events facts.
    """
    try:
        r = await cdp.eval(
            _RESOLVE_JS % (json.dumps(selector), json.dumps(clickable_sel)),
            timeout=6) or {}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "reason": "resolve_eval_error",
                "error": "%s:%s" % (type(exc).__name__, str(exc)[:160]),
                "selector": selector, "clickable_sel": clickable_sel,
                "ownRect": None, "hit": None, "point": None}
    r.setdefault("selector", selector)
    r.setdefault("clickable_sel", clickable_sel)
    return r


async def toggle_cluster_compact(cdp, wait_ms: float = 1200.0) -> dict:
    """Exit cluster fullscreen (compact view) with ONE DOM view-toggle click.

    Non-KPI: `counts_for_user_path=False`, `non_kpi_view_toggle=True`. Used only by the
    root-stop path when fullscreen covers the composer pause control. Waits (bounded,
    <= wait_ms) for `[data-label]` count < 2 (fullscreen off) then returns; never loops
    unbounded. Does not touch product state beyond the view toggle.
    """
    out = {"pointer_mode": "dom_view_toggle", "counts_for_user_path": False,
           "non_kpi_view_toggle": True, "dom_click_used": True,
           "ok": False, "reason": "", "before": None, "after": None, "waited_ms": 0.0}
    try:
        before = await cdp.eval(_LABEL_COUNT_JS, timeout=4)
        out["before"] = {"label_count": before}
    except Exception:  # noqa: BLE001
        pass
    try:
        r = await cdp.eval(_TOGGLE_COMPACT_JS, timeout=6) or {}
    except Exception as exc:  # noqa: BLE001
        out.update(reason="toggle_eval_error:%s" % str(exc)[:140])
        return out
    out["toggle"] = r
    if not r.get("ok"):
        out["reason"] = r.get("reason") or "toggle_failed"
        return out
    started = asyncio.get_event_loop().time()
    last = None
    # bounded: at most ~wait_ms (12 x 100ms by default); exits early when label_count < 2.
    ticks = max(1, int(wait_ms // 100))
    for _ in range(ticks):
        await asyncio.sleep(0.1)
        try:
            last = await cdp.eval(_LABEL_COUNT_JS, timeout=3)
        except Exception:  # noqa: BLE001
            last = None
        if isinstance(last, int) and last < 2:
            break
    elapsed = (asyncio.get_event_loop().time() - started) * 1000.0
    out["after"] = {"label_count": last}
    out["waited_ms"] = round(elapsed, 1)
    out["ok"] = True
    out["compacted"] = (isinstance(last, int) and last < 2)
    return out


def _is_fullscreen(state) -> bool:
    """Fullscreen iff the panel covers the viewport OR (labels>=2 AND the toggle text
    says '退出 / 回到 / 紧凑'). Pure predicate over a _STATE_JS snapshot."""
    st = state or {}
    blob = "%s %s" % (st.get("toggle_text") or "", st.get("toggle_title") or "")
    token = any(tok in blob for tok in ("退出", "回到", "紧凑"))
    try:
        labels = int(st.get("labels") or 0)
    except (TypeError, ValueError):
        labels = 0
    return bool(st.get("panel_covers_viewport") or (labels >= 2 and token))


async def ensure_cluster_compact(cdp, want_compact=True, wait_s: float = 1.5) -> dict:
    """Ensure the cluster panel is COMPACT (not fullscreen), with at most ONE view toggle.

    Fullscreen is detected from a live snapshot: panel rect covers the viewport, or
    labels>=2 while the toggle reads '退出/回到/紧凑'. When fullscreen, one DOM
    view-toggle on `[data-cluster-fs-toggle]` is performed (NON-KPI: counts_for_user_path
    =false, non_kpi_view_toggle=true, view_toggle_dom=true; `dom_click_used` stays False
    because that field describes the KPI action only), then a bounded wait (<= wait_s)
    for labels<2. Returns {before, after, clicked, ok, pause_hittable, ...}.

    The pause reachability probe (`pause.hittable = top===btn || btn.contains(top)`) is
    filled whenever the pause control is present.
    """
    out = {"pointer_mode": "dom_view_toggle", "counts_for_user_path": False,
           "non_kpi_view_toggle": True, "view_toggle_dom": False,
           "dom_click_used": False, "ok": False, "reason": "",
           "clicked": False, "was_fullscreen": None, "before": None, "after": None,
           "pause": None, "pause_hittable": None, "waited_ms": 0.0}
    try:
        before = await cdp.eval(_STATE_JS, timeout=6) or {}
    except Exception as exc:  # noqa: BLE001
        out.update(reason="state_error:%s" % str(exc)[:140])
        return out
    out["before"] = before
    was_fs = _is_fullscreen(before)
    out["was_fullscreen"] = was_fs
    out["pause"] = before.get("pause")
    out["pause_hittable"] = (before.get("pause") or {}).get("hittable")

    if not want_compact or not was_fs:
        out["ok"] = True
        out["reason"] = "want_compact_false" if not want_compact else "already_compact"
        out["after"] = before
        return out

    try:
        r = await cdp.eval(_TOGGLE_COMPACT_JS, timeout=6) or {}
    except Exception as exc:  # noqa: BLE001
        out.update(reason="toggle_eval_error:%s" % str(exc)[:140])
        return out
    out["toggle"] = r
    out["clicked"] = bool(r.get("ok"))
    out["view_toggle_dom"] = True
    if not r.get("ok"):
        out["reason"] = r.get("reason") or "toggle_failed"
        return out

    started = asyncio.get_event_loop().time()
    ticks = max(1, int(float(wait_s) / 0.1))
    after = before
    for _ in range(ticks):
        await asyncio.sleep(0.1)
        try:
            after = await cdp.eval(_STATE_JS, timeout=4) or after
        except Exception:  # noqa: BLE001
            pass
        try:
            labels = int(after.get("labels") or 0)
        except (TypeError, ValueError):
            labels = 0
        if (not _is_fullscreen(after)) and labels < 2:
            break
    out["after"] = after
    out["waited_ms"] = round((asyncio.get_event_loop().time() - started) * 1000.0, 1)
    out["pause"] = after.get("pause")
    out["pause_hittable"] = (after.get("pause") or {}).get("hittable")
    out["compacted"] = (not _is_fullscreen(after))
    out["ok"] = bool(out["compacted"])
    out["reason"] = "compacted" if out["ok"] else "still_fullscreen_after_toggle"
    return out


async def _dispatch_click(cdp, x: float, y: float, timeout: float = 8.0) -> dict:
    seq = []
    try:
        for params in (
            {"type": "mouseMoved", "x": x, "y": y, "button": "none", "clickCount": 0},
            {"type": "mousePressed", "x": x, "y": y, "button": "left",
             "buttons": 1, "clickCount": 1},
            {"type": "mouseReleased", "x": x, "y": y, "button": "left",
             "buttons": 0, "clickCount": 1},
        ):
            await cdp.cmd("Input.dispatchMouseEvent", params, timeout=timeout)
            seq.append(params["type"])
        return {"ok": True, "seq": seq}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "seq": seq,
                "error": "%s:%s" % (type(exc).__name__, str(exc)[:160])}


async def real_click(cdp, selector: str, note: str = "",
                     clickable_sel: str = "button") -> dict:
    """Trusted CDP pointer arm. Never falls back to a DOM click.

    `clickable_sel` is the nearest clickable ancestor used as the hit target (default
    `button`); existing calls `real_click(cdp, SEL, note=...)` keep working unchanged.
    """
    out = {
        "pointer_mode": "real", "selector": selector, "requested_selector": selector,
        "note": note, "clickable_sel": clickable_sel, "ok": False,
        "ownRect": None, "clickRect": None, "hit": None,
        "trusted_n": 0, "trusted": {"n": 0, "types": [], "items": []},
        "t_stop": None, "t_action": None, "dom_click_used": False,
        "verdict": "UNDECIDABLE", "reason": "",
    }

    selectors = [selector]
    if selector == PAUSE_SEL:
        selectors = [PAUSE_SEL] + PAUSE_FALLBACKS

    res = None
    best = None  # keep a resolution with an anchor even if no hit point landed
    for sel in selectors:
        r = await resolve_click_point(cdp, sel, clickable_sel) or {}
        if best is None:
            best = r
        if r.get("ok") and (r.get("hit") or {}).get("inAnchor") is True:
            res = r
            break
        if r.get("anchor_tag") or (r.get("ownRect") is not None):
            if best is None or best.get("reason") == "anchor_not_found":
                best = r
    if res is None:
        res = best or {}

    out["ownRect"] = res.get("ownRect")
    out["clickRect"] = res.get("clickRect")
    out["hit"] = res.get("hit")
    if res.get("probe"):
        out["probe"] = res.get("probe")
    if res.get("selector"):
        out["selector"] = res.get("selector")
    if not (res.get("ok") and (res.get("hit") or {}).get("inAnchor") is True):
        reason = res.get("reason") or "no_hit_in_anchor"
        if reason == "anchor_not_found":
            out.update(verdict="BLOCKED", reason="anchor_not_found")
        else:
            out.update(verdict="FAIL", reason="hit_not_in_anchor")
        return out

    selector_used = out["selector"]
    await ptr_install(cdp, selector_used, clickable_sel)
    t_page_before = await cdp.eval("performance.timeOrigin+performance.now()", timeout=4)
    pt = res.get("point") or {}
    d = await _dispatch_click(cdp, float(pt.get("x") or 0), float(pt.get("y") or 0))
    out["dispatch"] = d
    if not d.get("ok"):
        out.update(verdict="UNDECIDABLE", reason="dispatch_error")
        return out

    ev = await ptr_read(cdp)
    items = ev.get("items") or []
    trusted = [e for e in items if e.get("isTrusted") is True]
    trusted_in = [e for e in trusted if e.get("inTarget")]
    out["trusted_n"] = len(trusted)
    out["trusted"] = {"n": len(trusted), "n_in_target": len(trusted_in),
                      "types": sorted({e.get("type") for e in trusted}),
                      "items": trusted[:12], "raw_n": ev.get("n")}

    # t_stop = trusted pointerdown t; fallback to trusted click t; else None.
    pds = [e for e in trusted if e.get("type") == "pointerdown"]
    cls = [e for e in trusted if e.get("type") == "click"]
    pick = pds[-1] if pds else (cls[-1] if cls else None)
    out["t_stop"] = pick.get("t") if pick else None
    out["t_action"] = (cls[-1].get("t") if cls else
                       (pds[-1].get("t") if pds else t_page_before))

    if len(trusted) < 2:
        out.update(verdict="UNDECIDABLE", reason="pointer_trusted_evidence_missing")
        return out
    if trusted_in:
        out.update(verdict="PASS", ok=True, reason="trusted_pointer_on_target")
    else:
        out.update(verdict="FAIL", reason="trusted_pointer_landed_off_target")
    return out


async def dom_click_contrast(cdp, selector: str) -> dict:
    """Explicit DOM `.click()` contrast arm. NEVER counts for the user path."""
    try:
        v = await cdp.eval(_DOM_CLICK_JS % json.dumps(selector), timeout=6) or {}
    except Exception as exc:  # noqa: BLE001
        v = {"ok": False, "reason": "%s:%s" % (type(exc).__name__, str(exc)[:160])}
    out = {
        "pointer_mode": "dom_click", "selector": selector,
        "path_class": "contrast_not_user_path", "counts_for_user_path": False,
        "dom_click_used": True, "ok": bool(v.get("ok")),
        "t_dom": v.get("t_dom"), "ownRect": v.get("ownRect"),
        "verdict": "PASS" if v.get("ok") else "BLOCKED",
    }
    if not v.get("ok"):
        out["reason"] = v.get("reason") or "dom_click_failed"
    return out


async def red_first_proof(cdp) -> dict:
    """Instrument self-proof on a harmless transient target (NOT a product verdict).

    RED   : a pure DOM `.click()` must leave trusted_n == 0. We (a) record the factual
            assertion `trusted_n == 0`, and (b) run the counterfactual
            `assert trusted_n >= 2` which MUST raise AssertionError -- proving the
            PASS criterion can actually go red on a DOM click.
    GREEN : a real CDP pointer click on the same target must yield trusted_n >= 2.
    """
    out = {"note": "instrument self-proof; NOT a product verdict",
           "red_raised": False, "green_passed": False, "pair_ok": False,
           "red_evidence": {}, "green_evidence": {}}

    setup = await cdp.eval(_HARMLESS_INSTALL_JS, timeout=6) or {}
    sel = (setup or {}).get("selector") or HARMLESS_SEL
    try:
        # ---- RED: pure DOM click, capture listener installed first ----
        await ptr_install(cdp, sel)
        dom = await dom_click_contrast(cdp, sel)
        ev = await ptr_read(cdp)
        items = ev.get("items") or []
        trusted = [e for e in items if e.get("isTrusted") is True]
        trusted_n = len(trusted)
        saw_synthetic = any(e.get("isTrusted") is False for e in items)
        factual_ok = (trusted_n == 0)
        counterfactual_raised = False
        assert_text = "assert trusted_n >= 2, 'RED: DOM click must not satisfy trusted_n>=2'"
        try:
            assert trusted_n >= 2, (
                "RED counterfactual: DOM .click() must not satisfy trusted_n>=2")
        except AssertionError:
            counterfactual_raised = True
        out["red_evidence"] = {
            "target": sel,
            "harmless_setup": setup,
            "dom_return": dom,
            "trusted_n": trusted_n,
            "raw_n": ev.get("n"),
            "saw_synthetic_untrusted_event": saw_synthetic,
            "factual_trusted_n_eq_0": factual_ok,
            "counterfactual_assert_raised": counterfactual_raised,
            "counterfactual_assert_text": assert_text,
            "items": items[:8],
        }
        out["red_raised"] = bool(factual_ok and counterfactual_raised)

        # ---- GREEN: real CDP pointer click on the same target ----
        g = await real_click(cdp, sel, note="red_first_green")
        trusted_n_g = int(g.get("trusted_n") or 0)
        green_passed = bool(
            trusted_n_g >= 2
            and ((g.get("hit") or {}).get("inAnchor") is True)
            and g.get("ok") is True)
        out["green_evidence"] = {
            "target": sel,
            "trusted_n": trusted_n_g,
            "hit": g.get("hit"),
            "t_stop": g.get("t_stop"),
            "verdict": g.get("verdict"),
            "pointer_mode": g.get("pointer_mode"),
            "dom_click_used": g.get("dom_click_used"),
            "trusted_types": (g.get("trusted") or {}).get("types"),
        }
        out["green_passed"] = green_passed
    finally:
        try:
            await cdp.eval(_HARMLESS_REMOVE_JS, timeout=6)
        except Exception:  # noqa: BLE001
            pass

    out["pair_ok"] = bool(out["red_raised"] and out["green_passed"])
    return out


# ---------------------------------------------------------------- CLI (red-first)
def _main(argv) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="rp_v3 red-first instrument proof")
    ap.add_argument("--out", required=True, help="output JSON path")
    ap.add_argument("--cdp-port", type=int, default=int(os.environ.get("R9_CDP_PORT", "9403")))
    args = ap.parse_args(argv)

    probes = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "..", "..", "f27", "r9", "probes")
    probes = os.path.abspath(probes)
    if probes not in sys.path:
        sys.path.insert(0, probes)
    # cdp_common reads the port at import time -> set env BEFORE importing it.
    os.environ["R9_CDP_PORT"] = str(args.cdp_port)
    os.environ.setdefault("R9_VITE_PORT", str(5173 + (args.cdp_port - 9333)))
    import cdp_common as C  # noqa: E402

    async def _run():
        try:
            async with C.Cdp() as cdp:
                res = await red_first_proof(cdp)
                res["cdp_port"] = args.cdp_port
                res["page_url"] = (getattr(cdp, "page", None) or {}).get("url")
                return res
        except Exception as exc:  # noqa: BLE001
            return {"blocked": "BLOCKED(cdp_unavailable)",
                    "error": "%s:%s" % (type(exc).__name__, str(exc)[:300]),
                    "cdp_port": args.cdp_port,
                    "red_raised": False, "green_passed": False, "pair_ok": False}

    res = asyncio.run(_run())
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"out": args.out, "pair_ok": res.get("pair_ok"),
                      "red_raised": res.get("red_raised"),
                      "green_passed": res.get("green_passed"),
                      "blocked": res.get("blocked")}, ensure_ascii=False))
    return 0 if res.get("pair_ok") else 2


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv[1:]))
