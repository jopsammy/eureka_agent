# -*- coding: utf-8 -*-
"""F701-a shared harness: R17 dual-path (real pointer + DOM contrast) core.

Contract frozen by the F701-a group lead (v1, 2026-11-21):

  * `dual_click()` returns THREE top-level labels that must never be merged:
        pointer_mode  -> "real_pointer" | "dom_click" | "both"
        real_pointer  -> { verdict, ok, rect/ownRect/hit, xy, trusted, t_action }
        dom_click     -> { verdict, ok, t_action, path_class: "contrast_not_user_path" }
    `counts_for_user_path` is true ONLY for `real_pointer`.  A case-level PASS
    therefore has to name the path it was earned on; a DOM arm can never
    upgrade a case to PASS (`case_verdict()` enforces it).

  * Real pointer = CDP `Input.dispatchMouseEvent` (mouseMoved/mousePressed/
    mouseReleased).  `isTrusted` is captured by an in-page listener installed
    before the dispatch; zero trusted events => UNDECIDABLE (instrument did not
    observe the action), never PASS.

  * DOM `.click()` = explicit contrast arm only.  It is recorded, judged on its
    own field, and flagged `collision_risk` when it targets the SAME element as
    the real arm in the same run (destructive actions must be a separate case).

Discipline: read-only on the dev-77 stack; no product / kernel / bridge /
start_dev / public writes.  Evidence is run-scoped (`<out-dir>` refused when it
already holds another run's result.json).
"""
from __future__ import annotations

import asyncio
import argparse
import json
import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"D:\eureka_agent"
RUNROOT = os.path.join(ROOT, "test_reports", "r17_add_r17")
R17F_HARNESS = os.path.join(ROOT, "test_reports", "r17_ui_falsify", "_harness")
MACH = os.path.join(ROOT, ".opencode", "skills", "mdlt-machinery", "scripts")
for _p in (R17F_HARNESS, MACH):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import r17f_lib as F  # noqa: E402  (reuse frozen primitives, read-only)

# Frozen r17f primitives re-exported so case scripts have one import surface.
# (Read-only wrappers: behaviour is owned by r17f_lib; do not fork them here.)
snap = F.snap
wait_until = F.wait_until
new_session = F.new_session
type_and_enter = F.type_and_enter
select_session = F.select_session
click_real = F.click_real
click_real_text = F.click_real_text
click_dom = F.click_dom
click_node_real = F.click_node_real
kernel_terminal = F.kernel_terminal
kernel_state = F.kernel_state
kernel_health = F.kernel_health
kernel_latest_session = F.kernel_latest_session
kernel_first_session = F.kernel_first_session
bridge_state = F.bridge_state
bridge_messages = F.bridge_messages
bridge_health = F.bridge_health
cherry_row = F.cherry_row
cherry_by_kernel = F.cherry_by_kernel
newest_cherry_row = F.newest_cherry_row

C = F.C
PORTS = F.PORTS
CDP_PORT = F.CDP_PORT
VITE_PORT = F.VITE_PORT
KERNEL_PORT = F.KERNEL_PORT
BRIDGE_PORT = F.BRIDGE_PORT
CHERRY_DB = F.CHERRY_DB
KERNEL_DB = F.KERNEL_DB

STEP_WALL_S = 30.0
CASE_WALL_S = 110.0
STALL_S = 30.0

BUSY_STATES = ("running", "busy", "writing", "working", "streaming")
TERMINAL_STATES = ("terminated", "completed", "succeeded", "failed", "cancelled",
                   "canceled", "done")

_LAST_PROGRESS = time.monotonic()


def now_ms() -> int:
    return int(time.time() * 1000)


def free_mb() -> int:
    return F.free_mb()


def rss_mb() -> int:
    return F.rss_mb()


# --------------------------------------------------------------- evidence I/O
def evidence_dir() -> str | None:
    return os.environ.get("R17ADD_EVIDENCE_DIR") or os.environ.get("TEST_EVIDENCE_DIR")


def write_json(path: str, payload) -> str:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
    return path


def progress(event: str, **kw) -> None:
    global _LAST_PROGRESS
    _LAST_PROGRESS = time.monotonic()
    line = "PROGRESS " + json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                                     "elapsed_s": round(_LAST_PROGRESS, 2),
                                     "event": event, **kw}, ensure_ascii=False)
    print(line, flush=True)
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if path:
        try:
            with open(path, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except OSError:
            pass


def phase(name: str, status: str, detail: dict | None = None) -> None:
    d = evidence_dir()
    if not d:
        return
    try:
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "phases.jsonl"), "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"stage": name, "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                                 "status": status, "detail": detail or {}},
                                ensure_ascii=False) + "\n")
    except OSError:
        pass


# --------------------------------------------------------------- cdp page cache
CDP_PAGE_CACHE = os.path.join(RUNROOT, "_state", "cdp_page.json")


def _load_cached_page() -> dict | None:
    try:
        with open(CDP_PAGE_CACHE, "r", encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) and d.get("webSocketDebuggerUrl") else None
    except Exception:  # noqa: BLE001
        return None


def _save_cached_page(page) -> None:
    if not isinstance(page, dict) or not page.get("webSocketDebuggerUrl"):
        return
    try:
        os.makedirs(os.path.dirname(CDP_PAGE_CACHE), exist_ok=True)
        with open(CDP_PAGE_CACHE, "w", encoding="utf-8") as fh:
            json.dump({k: page.get(k) for k in ("id", "url", "title",
                                                "type", "webSocketDebuggerUrl")},
                      fh, ensure_ascii=False)
    except Exception:  # noqa: BLE001
        pass


def require_clean_out_dir(out_dir: str) -> None:
    """run-scoped uniqueness: refuse to reuse a dir that already holds a result."""
    marker = os.path.join(out_dir, "result.json")
    if os.path.exists(marker) and not os.environ.get("R17ADD_ALLOW_REUSE"):
        raise SystemExit("BLOCKED(evidence_dir_not_run_scoped): %s already has result.json" % out_dir)
    os.makedirs(out_dir, exist_ok=True)


# --------------------------------------------------------------- preflight
def _load_json(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return None


def provider_gate() -> dict:
    try:
        import mdlt_lib as M
        cfg = (_load_json(os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                                      "userData-77", "api-server-config-cache.json")) or {})
        r = M.ensure_provider_binding({"offset": F.OFFSET, "provider": "deepseek",
                                       "api_key": cfg.get("apiKey")})
        b = r.get("binding") or {}
        return {"ok": bool(r.get("ok")), "action": r.get("action"),
                "blocked_code": r.get("blocked_code"),
                "agent_model_bound": b.get("agent_model_bound"),
                "model_id": b.get("model_id"), "l2_source": b.get("l2_source")}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": "%s:%s" % (type(exc).__name__, str(exc)[:200])}


def page_url_ok(cdp) -> bool:
    try:
        return str(((cdp.page or {}).get("url")) or "").startswith(
            "http://127.0.0.1:%d" % VITE_PORT)
    except Exception:  # noqa: BLE001
        return False


async def ensure_eureka(cdp) -> dict:
    st = await F.snap(cdp)
    m = st.get("madoka") or {}
    out = {"before": {k: m.get(k) for k in ("present", "state", "phase")}, "clicked": False}
    if not m.get("present"):
        out.update(ok=False, reason="madoka_switch_absent")
        return out
    if m.get("state") == "eureka" and m.get("phase") == "idle":
        out.update(ok=True, after=m)
        return out
    c = await F.click_real(cdp, "[data-madoka-switch] [role=switch]", "madoka->eureka")
    out["clicked"] = c
    w = await F.wait_until(cdp, lambda s: (s.get("madoka") or {}).get("state") == "eureka"
                           and (s.get("madoka") or {}).get("phase") == "idle", budget_s=25.0)
    out.update(ok=bool(w.get("ok")), after=(w.get("snap") or {}).get("madoka"),
               waited_ms=w.get("waited_ms"))
    return out


async def ensure_panel(cdp) -> dict:
    st = await F.snap(cdp)
    if (st.get("panel") or {}).get("open"):
        return {"ok": True, "already": True}
    c = await F.click_real(cdp, "[data-cluster-tree-trigger]", "open cluster panel")
    w = await F.wait_until(cdp, lambda s: bool((s.get("panel") or {}).get("open")), budget_s=12.0)
    return {"ok": bool(w.get("ok")), "click": c, "waited_ms": w.get("waited_ms")}


async def run_preflight(cdp, group: str, case_id: str) -> dict:
    kh = F.kernel_health()
    bh = F.bridge_health()
    prov = provider_gate()
    avail = free_mb()
    st = await F.snap(cdp)
    checks = {
        "page_url_ok": page_url_ok(cdp),
        "kernel_healthy": kh.get("code") == 200 and bool(kh.get("healthy") or kh.get("ready")),
        "bridge_up": bh.get("code") == 200 and bh.get("kernelChannel") == "up",
        "bridge_kernel_matches": str(bh.get("kernelBaseUrl") or "").endswith(":%d" % KERNEL_PORT),
        "provider_model_bound": bool(prov.get("ok")),
        "model_is_deepseek_flash": "deepseek-flash" in str(prov.get("model_id") or ""),
        "textarea_present": bool((st.get("textarea") or {}).get("present")),
        "textarea_enabled": (st.get("textarea") or {}).get("disabled") is False,
        "eureka_state": (st.get("madoka") or {}).get("state") == "eureka",
        "avail_ge_6144": avail >= 6144,
        "rss_lt_1024": rss_mb() < 1024,
    }
    eur = None
    # UI self-heal: a reload left in flight by a killed case can leave the page
    # without a composer. Reload once (bounded) and re-read before declaring BLOCKED.
    if checks["page_url_ok"] and (not checks["textarea_present"]
                                  or not checks["eureka_state"]):
        try:
            progress("preflight.ui_reload")
            await cdp.cmd("Page.reload", {"ignoreCache": False}, timeout=15)
            for i in range(40):
                await asyncio.sleep(0.5)
                progress("preflight.ui_reload_wait", tick=i)
                st = await F.snap(cdp) or {}
                if (st.get("textarea") or {}).get("present") and st.get("madoka"):
                    break
            await asyncio.sleep(0.8)
            st = await F.snap(cdp) or {}
            checks["textarea_present"] = bool((st.get("textarea") or {}).get("present"))
            checks["textarea_enabled"] = (st.get("textarea") or {}).get("disabled") is False
            checks["eureka_state"] = (st.get("madoka") or {}).get("state") == "eureka"
            ui_healed = True
        except Exception as exc:  # noqa: BLE001
            ui_healed = {"error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}
    else:
        ui_healed = False
    if not checks["eureka_state"] and checks["page_url_ok"]:
        eur = await ensure_eureka(cdp)
        checks["eureka_state"] = bool(eur.get("ok"))
    blocking = ("page_url_ok", "kernel_healthy", "bridge_up", "bridge_kernel_matches",
                "provider_model_bound", "model_is_deepseek_flash", "textarea_present",
                "textarea_enabled", "eureka_state", "avail_ge_6144", "rss_lt_1024")
    ok = all(bool(checks.get(k)) for k in blocking)
    return {"schema": "r17add.preflight.v1", "recipe": group, "case_id": case_id,
            "ok": ok, "checks": checks, "missing": [k for k in blocking if not checks.get(k)],
            "ports": PORTS, "kernel": kh,
            "bridge": {k: bh.get(k) for k in ("code", "kernelChannel", "kernelBaseUrl", "pid")},
            "provider": prov, "avail_mb": avail, "rss_mb": rss_mb(),
            "ui_self_healed": ui_healed,
            "madoka": (eur or {}).get("after") or st.get("madoka"),
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}


# --------------------------------------------------------------- pointer arms
_PTR_INSTALL_JS = r"""
(() => {
  try {
    if (window.__r17add_ptr_off) { try { window.__r17add_ptr_off(); } catch (e) {} }
    window.__r17add_ptr = [];
    const SEL = %s;
    const rec = (type) => (e) => {
      try {
        if (window.__r17add_ptr.length >= 120) return;
        const el = e.target;
        const inTarget = !!(el && el.closest && SEL && el.closest(SEL));
        window.__r17add_ptr.push({
          type: type, isTrusted: e.isTrusted === true,
          x: Math.round(e.clientX || 0), y: Math.round(e.clientY || 0),
          tag: el && el.tagName ? el.tagName : null,
          cls: el ? String(el.getAttribute && el.getAttribute('class') || '').slice(0, 60) : null,
          inTarget: !!inTarget,
          clusterNode: el && el.closest ? ((el.closest('[data-cluster-node]') || {}).getAttribute
            ? el.closest('[data-cluster-node]').getAttribute('data-cluster-node') : null) : null,
          action: el && el.closest && el.closest('[data-cluster-action]')
            ? el.closest('[data-cluster-action]').getAttribute('data-cluster-action') : null,
          t: performance.timeOrigin + performance.now()
        });
      } catch (e) {}
    };
    const pd = rec('pointerdown'), cl = rec('click');
    document.addEventListener('pointerdown', pd, true);
    document.addEventListener('click', cl, true);
    window.__r17add_ptr_off = () => {
      document.removeEventListener('pointerdown', pd, true);
      document.removeEventListener('click', cl, true);
    };
    return {ok: true, timeOrigin: performance.timeOrigin};
  } catch (e) { return {ok: false, error: String(e && e.message || e)}; }
})()
"""

_PTR_READ_JS = r"""
(() => {
  try { return {ok: true, n: (window.__r17add_ptr || []).length,
                items: (window.__r17add_ptr || []).slice(),
                timeOrigin: performance.timeOrigin}; }
  catch (e) { return {ok: false, error: String(e && e.message || e)}; }
})()
"""


async def ptr_install(cdp, selector: str, wait_ms: float = 3.5) -> dict:
    """Install a trusted-event listener bound to `selector`; let the live page
    settle (cursor away) so the first event seen in a click is our dispatch."""
    r = await cdp.eval(_PTR_INSTALL_JS % json.dumps(selector), timeout=6) or {}
    # move the virtual cursor off-target so hover-triggered work cannot be
    # mistaken for the click we are about to dispatch.
    try:
        await cdp.cmd("Input.dispatchMouseEvent",
                      {"type": "mouseMoved", "x": 2, "y": 2, "button": "none",
                       "clickCount": 0}, timeout=wait_ms)
        await asyncio.sleep(wait_ms / 1000.0)
    except Exception:  # noqa: BLE001
        pass
    return r


async def ptr_read(cdp) -> dict:
    return await cdp.eval(_PTR_READ_JS, timeout=6) or {}


async def resolve_click_point(cdp, selector: str) -> dict:
    """Own rect + a hit-test point that actually lands inside the anchor.

    Uses the frozen `node_rect_js` for every selector: it reports `ownRect`
    (may be 0x0 for SVG wrappers) and walks visible children until
    `elementFromPoint` is inside the anchor (`hit.inAnchor`).
    """
    try:
        return await cdp.eval(F.node_rect_js(selector), timeout=5) or {}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "reason": "rect_eval_error",
                "error": "%s:%s" % (type(exc).__name__, str(exc)[:160])}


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


async def real_pointer_click(cdp, selector: str, note: str = "", expect_in_anchor: bool = True) -> dict:
    """Trusted pointer arm. Verdict is its own; never merged with the DOM arm."""
    out = {"pointer_mode": "real_pointer", "selector": selector, "note": note,
           "counts_for_user_path": True, "verdict": "UNDECIDABLE", "ok": False,
           "t_before": now_ms()}
    res = await resolve_click_point(cdp, selector)
    out["rect"] = res
    out["ownRect"] = res.get("ownRect")
    out["hit"] = res.get("hit")
    if not res.get("ok"):
        out.update(verdict="BLOCKED", reason=res.get("reason") or "no_hit_in_anchor")
        return out
    if expect_in_anchor and not (res.get("hit") or {}).get("inAnchor"):
        out.update(verdict="FAIL", reason="hit_not_in_anchor")
        return out
    await ptr_install(cdp, selector)
    t_page_before = await cdp.eval("performance.timeOrigin+performance.now()", timeout=4)
    x, y = float(res["point"]["x"]), float(res["point"]["y"])
    d = await _dispatch_click(cdp, x, y)
    out["dispatch"] = d
    if not d.get("ok"):
        out.update(verdict="UNDECIDABLE", reason="dispatch_error")
        return out
    t_page_after = await cdp.eval("performance.timeOrigin+performance.now()", timeout=4)
    ev = await ptr_read(cdp)
    items = ev.get("items") or []
    trusted = [e for e in items if e.get("isTrusted") or e.get("istrusted")]
    trusted_in = [e for e in trusted if e.get("inTarget")]
    out["xy"] = [x, y]
    out["t_page_before"] = t_page_before
    out["t_page_action"] = t_page_after
    out["t_action"] = t_page_after
    out["trusted"] = {"n": len(trusted), "n_in_target": len(trusted_in),
                      "types": sorted({e.get("type") for e in trusted}),
                      "items": trusted[:12], "raw_n": ev.get("n")}
    out["t_after"] = now_ms()
    if not trusted:
        out.update(verdict="UNDECIDABLE", reason="pointer_trusted_evidence_missing")
        return out
    if trusted_in:
        out.update(verdict="PASS", ok=True, reason="trusted_pointer_on_target")
    else:
        out.update(verdict="FAIL", ok=True, reason="trusted_pointer_landed_off_target")
    return out


async def dom_click_arm(cdp, selector: str, note: str = "") -> dict:
    """DOM `.click()` contrast arm. Explicitly NOT a user path."""
    js = ("(()=>{const e=document.querySelector(%s);"
          "if(!e)return{ok:false,reason:'not_found'};"
          "const r=e.getBoundingClientRect();"
          "try{const t=performance.timeOrigin+performance.now();e.click();"
          "return{ok:true,t:t,ownRect:{x:r.x,y:r.y,w:r.width,h:r.height}};}"
          "catch(x){return{ok:false,reason:String(x&&x.message||x)}};})()"
          % json.dumps(selector))
    v = await cdp.eval(js, timeout=6) or {}
    out = {"pointer_mode": "dom_click", "selector": selector, "note": note,
           "path_class": "contrast_not_user_path", "counts_for_user_path": False,
           "raw": v, "ok": bool(v.get("ok")), "t_action": v.get("t"),
           "ownRect": v.get("ownRect")}
    out["verdict"] = "PASS" if v.get("ok") else "BLOCKED"
    if not v.get("ok"):
        out["reason"] = v.get("reason") or "dom_click_failed"
    return out


def check_collision(mode: str, real_selector: str, dom_selector: str,
                    allow_same_target: bool = False) -> dict:
    """Pure guard (no CDP): a same-target double activation is refused unless
    explicitly allowed, because two arms on one control invalidate the run."""
    same = dom_selector == real_selector
    blocked = bool(mode == "both" and same and not allow_same_target)
    return {"mode": mode, "same_target": same, "allow_same_target": allow_same_target,
            "blocked": blocked,
            "reason": "same_target_double_action_refused" if blocked else None}


async def dual_click(cdp, real_selector: str, *, dom_selector: str | None = None,
                     mode: str = "real", note: str = "",
                     allow_same_target: bool = False,
                     expect_in_anchor: bool = True) -> dict:
    """Same-run dual path with separated labels.

    mode: "real" | "dom" | "both".  "both" with the same selector is refused
    unless `allow_same_target=True` (double-activating one control would
    invalidate the run); destructive flows must split into two case ids.
    """
    if mode not in ("real", "dom", "both"):
        raise ValueError("mode must be real|dom|both")
    dom_selector = dom_selector or real_selector
    guard = check_collision(mode, real_selector, dom_selector, allow_same_target)
    out = {"trace": "r17add.dual_click.v1", "mode": mode, "note": note,
           "real_selector": real_selector, "dom_selector": dom_selector,
           "same_target": guard["same_target"],
           "collision_risk": False,
           "pointer_mode": None, "real_pointer": None, "dom_click": None,
           "counts_for_user_path": False, "verdict": "UNDECIDABLE",
           "paths": {}}
    if guard["blocked"]:
        out["collision_risk"] = True
        out["verdict"] = "BLOCKED"
        out["reason"] = guard["reason"]
        return out
    if mode in ("real", "both"):
        out["real_pointer"] = await real_pointer_click(
            cdp, real_selector, note + " (real pointer)", expect_in_anchor)
        out["counts_for_user_path"] = out["real_pointer"]["counts_for_user_path"]
    if mode in ("dom", "both"):
        out["dom_click"] = await dom_click_arm(cdp, dom_selector, note + " (DOM contrast)")
    out["pointer_mode"] = {"real": "real_pointer", "dom": "dom_click",
                           "both": "both"}[mode]
    real_v = (out["real_pointer"] or {}).get("verdict")
    dom_v = (out["dom_click"] or {}).get("verdict")
    out["paths"] = {"real_pointer": real_v, "dom_click": dom_v}
    # the merged label only ever describes the USER path.
    out["verdict"] = real_v if mode in ("real", "both") else "OBSERVED_ONLY"
    if mode == "dom":
        out["verdict"] = "OBSERVED_ONLY"
    return out


def case_verdict(real_verdict: str | None, dom_verdict: str | None,
                 basis: str = "real_pointer") -> dict:
    """Case-level verdict that names its path; DOM can never produce PASS."""
    if basis == "real_pointer":
        v = real_verdict or "UNDECIDABLE"
    elif basis == "dom_click":
        # a DOM-only run is a contrast/observation, not a user-path PASS.
        v = "OBSERVED_ONLY" if dom_verdict == "PASS" else (dom_verdict or "UNDECIDABLE")
    else:
        v = "UNDECIDABLE"
    return {"verdict": v, "basis": basis, "real_pointer": real_verdict,
            "dom_click": dom_verdict,
            "note": "PASS 只由 real_pointer 取得；dom_click 不计入用户路径"}


# --------------------------------------------------------------- wall & bodies
async def _stall_watchdog(task: asyncio.Task, case_s: float, stall_s: float,
                          started: float) -> str | None:
    while not task.done():
        await asyncio.sleep(0.5)
        now = time.monotonic()
        if now - _LAST_PROGRESS > stall_s:
            task.cancel()
            return "stall"
        if now - started > case_s:
            task.cancel()
            return "case_wall"
    return None


async def run_case_body(body, case_s: float = CASE_WALL_S, stall_s: float = STALL_S):
    global _LAST_PROGRESS
    _LAST_PROGRESS = time.monotonic()
    started = time.monotonic()
    task = asyncio.create_task(body())
    wd = asyncio.create_task(_stall_watchdog(task, case_s, stall_s, started))
    try:
        return await task, None
    except asyncio.CancelledError:
        return None, (wd.result() if wd.done() else "cancelled")
    finally:
        if not wd.done():
            wd.cancel()
        try:
            await wd
        except (asyncio.CancelledError, Exception):  # noqa: BLE001
            pass


def make_argparser(recipe_id: str, version: str, extra=None):
    ap = argparse.ArgumentParser(description="%s v%s (R17 dual-path MDLT)" % (recipe_id, version))
    ap.add_argument("--case-id", default=recipe_id)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--target", default="auto")
    ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--pointer-mode", choices=["real", "dom", "both"], default="real")
    ap.add_argument("--case-wall", type=float, default=CASE_WALL_S)
    ap.add_argument("--stall-s", type=float, default=STALL_S)
    if extra:
        extra(ap)
    return ap


def finish(rec: dict, out_dir: str) -> int:
    rec["case_verdict"] = rec.get("verdict")
    rec["path_note"] = "PASS 必须注明路径；DOM 对照不得替代真实指针"
    write_json(os.path.join(out_dir, "result.json"), rec)
    env_path = os.environ.get("TEST_WALL_CASE_RESULT_FILE")
    if env_path:
        try:
            write_json(env_path, rec)
        except OSError:
            pass
    print(json.dumps({"case_id": rec.get("case_id"), "recipe": rec.get("recipe"),
                      "verdict": rec.get("case_verdict"), "basis": rec.get("basis"),
                      "reason": rec.get("reason"), "out": out_dir}, ensure_ascii=False))
    v = rec.get("case_verdict")
    return 0 if v == "PASS" else (4 if v in ("UNDECIDABLE", "OBSERVED_ONLY") else 1)


def main_envelope(recipe_id: str, version: str, args, body) -> int:
    """Standard case envelope: P0 preflight -> body -> four-value result."""
    out_dir = os.path.abspath(args.out_dir)
    require_clean_out_dir(out_dir)
    os.environ.setdefault("R17ADD_EVIDENCE_DIR", out_dir)
    rec = {"schema": "r17add.case.v1", "recipe": recipe_id, "recipe_version": version,
           "case_id": args.case_id, "pointer_mode_arg": args.pointer_mode,
           "target_arg": args.target,
           "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "verdict": None, "basis": "real_pointer" if args.pointer_mode != "dom" else "dom_click",
           "reason": ""}
    t0 = time.monotonic()

    async def _run():
        # CDP /json/list is served by the browser process and can be slow while a
        # renderer reload/blocks. Retry the page discovery (bounded) instead of
        # reporting cdp_unreachable on the first 5s hiccup. If discovery keeps
        # failing, fall back to the last known page websocket (target ids survive
        # renderer reloads), which bypasses /json/list entirely.
        cdp = None
        last_exc = None
        for attempt in range(3):
            try:
                cdp = C.Cdp()
                break
            except Exception as exc:  # noqa: BLE001
                last_exc = exc
                progress("cdp.connect_retry", attempt=attempt + 1,
                         error="%s:%s" % (type(exc).__name__, str(exc)[:120]))
                await asyncio.sleep(1.5 * (attempt + 1))
        if cdp is None:
            cached = _load_cached_page()
            if cached:
                try:
                    cdp = C.Cdp(page=cached)
                    progress("cdp.connect_cached", url=str(cached.get("url"))[:80])
                except Exception as exc:  # noqa: BLE001
                    progress("cdp.connect_cached_failed",
                             error="%s:%s" % (type(exc).__name__, str(exc)[:120]))
        if cdp is None:
            raise last_exc if last_exc else RuntimeError("cdp_unreachable")
        _save_cached_page(getattr(cdp, "page", None))
        async with cdp as cdp:
            rec["cdp_page"] = (getattr(cdp, "page", None) or {}).get("url")
            pf = await run_preflight(cdp, recipe_id, args.case_id)
            rec["preflight"] = pf
            write_json(os.path.join(out_dir, "preflight.json"), pf)
            phase("P0", "PASS" if pf.get("ok") else "BLOCKED", pf.get("checks"))
            if not pf.get("ok"):
                rec.update(verdict="BLOCKED", reason="preflight:" + ",".join(pf.get("missing") or []))
                return
            await body(cdp, rec)

    body_coro, why = asyncio.run(_wrap_wall(_run(), rec, args))
    if why == "stall":
        rec.setdefault("verdict", "UNDECIDABLE")
        rec["reason"] = "stall_%ss_no_progress" % args.stall_s
        rec["stall"] = True
    elif why == "case_wall":
        rec.setdefault("verdict", "UNDECIDABLE")
        rec["reason"] = "case_wall_exceeded"
        rec["case_wall"] = True
    elapsed = time.monotonic() - t0
    rec["wall_s"] = round(elapsed, 2)
    tw = {"schema": "r17add.time_wall.v1", "step_s": STEP_WALL_S,
          "case_s": args.case_wall, "stall_s": args.stall_s,
          "actual_elapsed_s": round(elapsed, 2),
          "overrun": elapsed > args.case_wall,
          "approved_exception": None}
    write_json(os.path.join(out_dir, "time_wall.json"), tw)
    phase("P3", "CLOSED", {"wall_s": rec["wall_s"], "verdict": rec.get("verdict")})
    return finish(rec, out_dir)


async def _wrap_wall(coro, rec, args):
    async def _inner():
        try:
            await coro
        except Exception as exc:  # noqa: BLE001
            rec.update(verdict="UNDECIDABLE",
                       reason="%s:%s" % (type(exc).__name__, str(exc)[:300]),
                       traceback=traceback.format_exc()[-1600:])

    _res, why = await run_case_body(_inner, args.case_wall, args.stall_s)
    return _res, why


def http_json_status(method: str, url: str, timeout: float = 6.0) -> dict:
    """Like r17f_lib.http_json BUT keeps HTTP status on 4xx/5xx.

    r17f_lib collapses `HTTPError` into code="ERR", which makes a legitimate
    404 indistinguishable from a transport failure. The state-core recipe must
    tell 404 from ERR, so this variant surfaces `e.code`.
    """
    import urllib.error
    import urllib.request
    req = urllib.request.Request(url, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read().decode("utf-8", "replace")
            try:
                return {"code": r.status, "json": json.loads(body), "body": body[:600]}
            except Exception:  # noqa: BLE001
                return {"code": r.status, "json": None, "body": body[:600]}
    except urllib.error.HTTPError as e:
        try:
            body = e.read().decode("utf-8", "replace")
        except Exception:  # noqa: BLE001
            body = ""
        try:
            payload = json.loads(body) if body else None
        except Exception:  # noqa: BLE001
            payload = None
        return {"code": e.code, "json": payload, "body": body[:600],
                "error": "HTTPError:%s" % e.code}
    except Exception as exc:  # noqa: BLE001
        return {"code": "ERR", "json": None,
                "error": "%s:%s" % (type(exc).__name__, str(exc)[:200])}


def kernel_state_raw(kid: str, timeout: float = 6.0) -> dict:
    return http_json_status("GET", "%s/session/%s/state" % (F.KERNEL, kid), timeout)


def bridge_state_raw(kid: str, timeout: float = 6.0) -> dict:
    return http_json_status("GET", "%s/api/session/%s/state" % (F.BRIDGE, kid), timeout)


# --------------------------------------------------------------- selector helpers
def node_selector(node_id: str) -> str:
    return '[data-cluster-node="%s"]' % node_id


def action_selector(node_id: str, kind: str = "terminate") -> str:
    return '[data-cluster-action="%s"][data-cluster-action-target="%s"]' % (kind, node_id)


CONFIRM_SELECTOR = '[data-terminate-confirm="true"], [data-terminate-entry="true"]'


def pick_root(st) -> dict | None:
    for n in st.get("nodes") or []:
        if n.get("role") == "root" or n.get("solver") == "true" or str(n.get("depth")) == "0":
            return n
    return (st.get("nodes") or [None])[0]


def pick_busy_children(st, root_id=None) -> list:
    out = []
    for n in st.get("nodes") or []:
        if root_id and n.get("id") == root_id:
            continue
        if str(n.get("terminated")).lower() == "true":
            continue
        if str(n.get("state") or "").lower() in BUSY_STATES or \
                str(n.get("activity") or "").lower() in BUSY_STATES:
            out.append(n)
    return out
