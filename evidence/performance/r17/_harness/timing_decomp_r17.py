# -*- coding: utf-8 -*-
"""R17-A W7 · live timing decomposition: t_click / t_main / t_ui -> A_main / B_render / D_total.

Reuses the W2/W3 code path (`stop_pilot_r17.run`) WITHOUT rewriting it:
  * optional pre-boot C2 override (C0/C2 pair) via the W3 paired module's `preboot_c2`;
  * installs a read-only in-page capture (main-process terminal record/frame + cluster
    terminal event + click marks) BEFORE the stop click;
  * after the case, reads the capture back and selects `t_main` from a *main-process*
    timestamp only (`atMs` / `confirmedAt` / event `endedAt`), never a renderer proxy;
  * computes the per-sample identity `|D_total - (A_main + B_render)| <= 2ms`.

Run ONLY through `test_reports/_harness/test_entry_adapter.py` (F40).
Writes only under `test_reports/r17/**` (`--out-dir`). No product/kernel/bridge writes.

Walls: TOTAL_WALL_S=112, inner SP wall 88 (preboot pair) / 100 (gate run), STEP 30.
"""
from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
import os
import sys
import time
import traceback

ROOT = r"D:\eureka_agent"
HERE = os.path.dirname(os.path.abspath(__file__))
PAIRED = os.path.join(ROOT, "test_reports", "r17", "paired")
for p in (HERE, PAIRED):
    if p not in sys.path:
        sys.path.insert(0, p)

# F34 kernel face must be set BEFORE importing the shared helper (it snapshots env at import).
# (Same import-order class as the W3-R3 wrapper D-T2; fixed here explicitly.)
_R17_OFFSET = int(os.environ.get("R17_OFFSET", "70"))
_R17_INSTANCE = os.environ.get("R17_INSTANCE_TAG", "dev-%d" % _R17_OFFSET)
os.environ.setdefault("F34_KERNEL_BACKEND", "prokaryon")
os.environ.setdefault("F34_KERNEL_BASE",
                      "http://127.0.0.1:%s" % os.environ.get("R17_KERNEL_PORT", "23342"))
os.environ.setdefault("F34_KERNEL_DB",
                      os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                                   "kernel-data", "truth_eureka.db"))
os.environ.setdefault("R155F_AGENTS_DB",
                      os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                                   "userData", "Data", "agents.db"))
os.environ.setdefault("R9_CDP_PORT", os.environ.get("R17_CDP_PORT", str(9333 + _R17_OFFSET)))
os.environ.setdefault("R9_VITE_PORT", os.environ.get("R17_VITE_PORT", str(5173 + _R17_OFFSET)))

import f02deep_common_r17 as L  # noqa: E402
import importlib.util as _ilu  # noqa: E402


def _load_sp():
    # R17 W13 (GN-004 OBS-12): load the RESTORED source file only.
    # NO silent pyc fallback: if source is missing -> explicit failure (no opaque .pyc load).
    _src = os.path.join(HERE, "stop_pilot_r17.py")
    if not os.path.isfile(_src):
        raise RuntimeError(
            "stop_pilot_r17.py source missing; refusing silent pyc fallback (R17 W13)"
        )
    _spec = _ilu.spec_from_file_location("stop_pilot_r17", _src)
    _m = _ilu.module_from_spec(_spec)
    sys.modules["stop_pilot_r17"] = _m
    _spec.loader.exec_module(_m)
    return _m


SP = _load_sp()
if os.environ.get("R17_V2") == "1":
    import w16_v2_prompt as _V2  # noqa: E402
    SP.tree_prompt_longwindow = _V2.tree_prompt_longwindow_v2
import term_timing_r17 as TT  # noqa: E402

TOTAL_WALL_S = float(os.environ.get("R17_TD_WALL_S", "112"))
SP_INNER_WALL_PREBOOT = 84.0
SP_INNER_WALL_PLAIN = 100.0
RELOAD_WALL_S = 25.0
LEASE_POLL_S = 1.2

# R17-BLOCK-PRE: read-only renderer attribution (profiler + longtask). Default OFF.
PROFILE = (os.environ.get("R17_PROFILE") or "").strip().lower() in ("1", "on", "true")
LT_INSTALL_JS = r"""(()=>{try{
  if(window.__r17ltpo){try{window.__r17ltpo.disconnect();}catch(_){}}
  window.__r17lt=[];window.__r17lt0=performance.timeOrigin;
  const po=new PerformanceObserver(function(l){try{
    const es=l.getEntries();
    for(let i=0;i<es.length;i++){const e=es[i];
      if(window.__r17lt.length<400){window.__r17lt.push({at:performance.timeOrigin+e.startTime,dur:e.duration});}
    }}catch(_){}});
  po.observe({entryTypes:['longtask']});
  window.__r17ltpo=po;
  return {ok:true,timeOrigin:performance.timeOrigin};
}catch(e){return {ok:false,error:String(e&&e.message||e)};}})()"""
LT_READ_JS = r"""(()=>{try{
  return {ok:true,t0:performance.timeOrigin,
          now:performance.timeOrigin+performance.now(),
          n:(window.__r17lt||[]).length,
          lt:(window.__r17lt||[]).slice()};
}catch(e){return {ok:false,error:String(e&&e.message||e)};}})()"""


def _prog(event, **kw):
    line = "PROGRESS " + json.dumps(
        {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "event": event, **kw}, ensure_ascii=False)
    print(line, flush=True)
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if path:
        try:
            with open(path, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except OSError:
            pass


async def _heartbeat():
    while True:
        _prog("hb")
        await asyncio.sleep(5)


def _load_paired():
    """Reuse the W3 pre-boot helpers (read-only import; the paired file is not modified)."""
    path = os.path.join(PAIRED, "01_paired_stop_r17.py")
    spec = importlib.util.spec_from_file_location("r17_paired_stop_w7", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _leases_once():
    r = L.http_json("GET", L.KERNEL + "/aep/leases", timeout=4)
    # R17-RERUN leaf A (2026-11-22): L.http_json returns the parsed payload under `json`
    # (`body` is the raw string). Reading `body` here made every lease snapshot rows=[] and
    # reported a false `lease_window_absent`. Instrument-only fix; no predicate change.
    body = r.get("json")
    if body is None and isinstance(r.get("body"), (list, dict)):
        body = r.get("body")
    if r.get("code") != 200 or not isinstance(body, list):
        return {"code": r.get("code"), "rows": []}
    rows = []
    for row in body:
        try:
            ttl = int(row.get("expires_at_ms")) - int(row.get("acquired_at_ms"))
        except (TypeError, ValueError):
            ttl = None
        rows.append({"session_id": row.get("session_id"), "state": row.get("state"),
                     "ttl_ms": ttl, "expires_at_ms": row.get("expires_at_ms")})
    return {"code": 200, "rows": rows}


async def _lease_watch(bucket, stop_evt):
    """Bounded observation loop (cancelled by the case wall; never unbounded)."""
    while not stop_evt.is_set():
        try:
            snap = await asyncio.wait_for(asyncio.to_thread(_leases_once), timeout=8)
        except Exception as exc:  # noqa: BLE001
            snap = {"code": "ERR", "error": "%s:%s" % (type(exc).__name__, str(exc)[:80]),
                    "rows": []}
        bucket.append({"at": L.now_ms(), **snap})
        try:
            await asyncio.wait_for(stop_evt.wait(), timeout=LEASE_POLL_S)
        except asyncio.TimeoutError:
            continue


def _first_nonroot_flip(flips, root_id):
    desc = {k: v for k, v in (flips or {}).items() if v is not None and k != root_id}
    if not desc:
        return None, None
    item = min(desc.items(), key=lambda kv: kv[1])
    return item[1], item[0]


def _pick_click(capture, t_click):
    clicks = (capture or {}).get("clicks") or []
    if not isinstance(t_click, (int, float)):
        return None
    best, best_d = None, 1e18
    for c in clicks:
        at = c.get("at")
        if not isinstance(at, (int, float)):
            continue
        d = abs(float(at) - float(t_click))
        if d < best_d:
            best, best_d = c, d
    if best is None:
        return None
    return {"click": best, "delta_ms": round(best_d, 1)}


async def run(args):
    rec = {"schema": "r17.w7.timing_decomp.v1", "case_id": args.case_id,
           "mode": args.mode, "preboot_c2": args.preboot_c2,
           "order_index": args.order_index, "leaf_ping_n": int(args.leaf_ping_n),
           "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "red_first": TT.red_first_pair(), "red_first_commit": TT.red_first_commit_mark(),
           "red_first_store": TT.red_first_store(),
           "verdict": None, "reason": "",
           "t_click": None, "t_main": None, "t_ui": None,
           "commit_mark": None, "D_commit": None, "D_DOM": None,
           "metrics": None, "product_kpi": None}
    if not rec["red_first"].get("pair_ok"):
        rec.update(verdict="UNDECIDABLE", reason="red_first_pair_failed")
        return rec
    if not rec["red_first_store"].get("pair_ok"):
        rec.update(verdict="UNDECIDABLE", reason="red_first_store_failed")
        return rec
    asyncio.create_task(_heartbeat())
    _prog("start", case_id=args.case_id, mode=args.mode, preboot=args.preboot_c2)

    preboot = None
    if args.preboot_c2 in ("on", "off"):
        paired = _load_paired()
        try:
            async with L.C.Cdp() as cdp:
                preboot = await asyncio.wait_for(
                    paired.preboot_c2(cdp, args.preboot_c2), timeout=RELOAD_WALL_S + 8)
        except Exception as exc:  # noqa: BLE001
            preboot = {"ok": False, "error": "%s:%s" % (type(exc).__name__, str(exc)[:200])}
        rec["preboot"] = preboot
        if not preboot.get("ok"):
            rec.update(verdict="UNDECIDABLE", reason="c2_override_not_established")
            return rec
        await asyncio.sleep(1.5)

    # Install the read-only capture on the CURRENT document (before injection/click).
    try:
        async with L.C.Cdp() as cdp:
            rec["capture_install"] = await cdp.eval(TT.INSTALL_JS, timeout=8)
    except Exception as exc:  # noqa: BLE001
        rec["capture_install"] = {"installed": False,
                                  "error": "%s:%s" % (type(exc).__name__, str(exc)[:160])}
        rec.update(verdict="UNDECIDABLE", reason="capture_install_failed")
        return rec

    SP.TOTAL_WALL_S = (SP_INNER_WALL_PREBOOT if preboot is not None else SP_INNER_WALL_PLAIN)
    if (os.environ.get("R17_TREE_PROMPT") or "").strip().lower().startswith("longwindow"):
        # W16 long-window: build ~25-35s + root bash ~69s => gate window ~79-100s.
        # Poll until ~100s; single-case stays <=115s (F40 case wall).
        SP.TOTAL_WALL_S = float(os.environ.get("R17_SP_WALL", "100"))
        SP.LOOP_TAIL_S = 4.0
        SP.POLL_S = 0.3
    ns = argparse.Namespace(case_id=args.case_id, mode=args.mode,
                            leaf_ping_n=int(args.leaf_ping_n), arm="clean",
                            out_dir=args.out_dir)

    # R17-BLOCK-PRE (2026-11-20): READ-ONLY renderer attribution probe.
    # `R17_PROFILE=on` -> V8 CPU profile of the page main thread + PerformanceObserver
    # longtask timeline, held across the whole stop case. Zero product change; the profile
    # is written under --out-dir only. Timings measured under the profiler are an
    # attribution arm, NOT a KPI baseline (sampling overhead noted in the report).
    prof = None
    if PROFILE:
        try:
            prof = L.C.Cdp()
            await prof.__aenter__()
            await prof.cmd("Profiler.enable", timeout=10)
            await prof.cmd("Profiler.setSamplingInterval", {"interval": int(os.environ.get(
                "R17_PROFILE_INTERVAL_US", "200"))}, timeout=10)
            rec["longtask_install"] = await prof.eval(LT_INSTALL_JS, timeout=10)
            await prof.cmd("Profiler.start", timeout=10)
            rec["profile_start_epoch"] = L.now_ms()
        except Exception as exc:  # noqa: BLE001
            rec["profile_start_error"] = "%s:%s" % (type(exc).__name__, str(exc)[:200])
            prof = None

    lease_bucket = []
    stop_evt = asyncio.Event()
    lease_task = asyncio.create_task(_lease_watch(lease_bucket, stop_evt))
    _case_t0_ms = L.now_ms()
    try:
        inner = await asyncio.wait_for(SP.run(ns), timeout=SP.TOTAL_WALL_S + 15)
    except asyncio.TimeoutError:
        inner = {"verdict": "UNDECIDABLE", "reason": "inner_stop_pilot_wall_exceeded"}
    except Exception as exc:  # noqa: BLE001
        inner = {"verdict": "UNDECIDABLE",
                 "reason": "%s:%s" % (type(exc).__name__, str(exc)[:300]),
                 "traceback": traceback.format_exc()[-1200:]}
    finally:
        stop_evt.set()
        try:
            await asyncio.wait_for(lease_task, timeout=3)
        except Exception:  # noqa: BLE001
            lease_task.cancel()
        if prof is not None:
            try:
                rec["profile_stop_epoch"] = L.now_ms()
                pr = await prof.cmd("Profiler.stop", timeout=25)
                profile = (pr or {}).get("profile") or {}
                prof_path = os.path.join(args.out_dir, "profile.cpuprofile")
                try:
                    os.makedirs(args.out_dir, exist_ok=True)
                    with open(prof_path, "w", encoding="utf-8") as fh:
                        json.dump(profile, fh)
                    rec["profile_path"] = prof_path
                except OSError as exc:
                    rec["profile_write_error"] = str(exc)
                rec["profile_meta"] = {
                    "startTime_us": profile.get("startTime"),
                    "endTime_us": profile.get("endTime"),
                    "samples": len(profile.get("samples") or []),
                    "nodes": len(profile.get("nodes") or []),
                }
                rec["longtasks"] = await prof.eval(LT_READ_JS, timeout=10)
            except Exception as exc:  # noqa: BLE001
                rec["profile_stop_error"] = "%s:%s" % (type(exc).__name__, str(exc)[:200])
            finally:
                try:
                    await prof.__aexit__(None, None, None)
                except Exception:  # noqa: BLE001
                    pass
    rec["inner"] = inner
    rec["gate"] = {"node_count": inner.get("node_count_at_stop"),
                   "label_count": inner.get("label_count_at_stop"),
                   "root_busy": (inner.get("last_poll") or {}).get("root_busy"),
                   "busy_n": inner.get("busy_n_at_stop"),
                   "reached": inner.get("node_count_at_stop") is not None}
    rec["inner_verdict"] = inner.get("verdict")
    rec["inner_reason"] = inner.get("reason")
    # W16-v2: kernel-side session count for THIS case (second evidence source vs DOM).
    # Counted as kernel sessions created since just before SP.run (tree is fully built
    # before the root bash/summary, so this equals the at-gate count).
    try:
        _rows = L.kernel_sessions(600) or []
        rec["kernel_session_count_at_gate"] = sum(
            1 for _s in _rows
            if int(((_s.get("time") or {}).get("created")) or 0) >= int(_case_t0_ms) - 2000)
    except Exception:  # noqa: BLE001
        rec["kernel_session_count_at_gate"] = None

    # Read the capture back from the still-live page.
    try:
        async with L.C.Cdp() as cdp:
            capture = await cdp.eval(TT.READ_JS, timeout=8)
    except Exception as exc:  # noqa: BLE001
        capture = {"present": False,
                   "error": "%s:%s" % (type(exc).__name__, str(exc)[:160])}
    rec["capture"] = capture

    root = inner.get("root") or {}
    root_id = root.get("cherry")
    if args.mode == "child-stop":
        target_ids = [inner.get("child_stop_target")] if inner.get("child_stop_target") else []
        if not target_ids:
            target_ids = list(inner.get("watch_ids") or [])
    else:
        target_ids = [root_id] if root_id else list(inner.get("watch_ids") or [])

    # R17-A3 W15: direct-read the main-process terminalRecordStore (second read channel).
    # Same read path for C0 and C2: the store holds the record IF it was produced,
    # regardless of whether the `onTerminalRecord` push was captured. Query every id we
    # might key on (root + watch ids + first-nonroot) so the root record is found even
    # when only a child id is known.
    store_ids = []
    for cand in (list(target_ids or []) + [root_id] + list(inner.get("watch_ids") or [])):
        if isinstance(cand, str) and cand and cand not in store_ids:
            store_ids.append(cand)
    store_payload = None
    store_flat = {"records": [], "errors": ["not_queried"], "ok": False}
    if store_ids:
        try:
            async with L.C.Cdp() as cdp:
                store_payload = await L.eval_async(cdp, TT.store_records_js(store_ids), timeout=10)
        except Exception as exc:  # noqa: BLE001
            store_payload = {"ok": False,
                             "error": "%s:%s" % (type(exc).__name__, str(exc)[:160])}
        if isinstance(store_payload, dict) and store_payload.get("__exception"):
            store_payload = {"ok": False, "error": "js_exception"}
        store_flat = TT.flatten_store_records(store_payload, fetched_at=L.now_ms())
    rec["store_readback"] = {"ids": store_ids, "payload": store_payload,
                             "records": store_flat.get("records"),
                             "errors": store_flat.get("errors"),
                             "ok": store_flat.get("ok")}

    # Oracle-scope correction (D-T1): SP's `_truth_terminal(root_k)` checks the ROOT session,
    # which is the wrong scope for the child-stop control arm. Query the TARGET session.
    target_kernel = None
    target_terminal = None
    try:
        kmap = L.kernel_ids_for([i for i in target_ids if isinstance(i, str)]) or {}
        target_kernel = kmap.get(target_ids[0]) if target_ids else None
        if target_kernel:
            target_terminal = await SP._truth_terminal(target_kernel)
    except Exception as exc:  # noqa: BLE001
        target_terminal = {"count": None,
                           "null_reason": "%s:%s" % (type(exc).__name__, str(exc)[:120])}
    rec["target_kernel"] = target_kernel
    rec["target_terminal"] = target_terminal
    target_terminal_count = (target_terminal or {}).get("count")
    root_scope_oracle_defect = bool(inner.get("reason") == "selfcheck_failed")
    rec["oracle_scope"] = {
        "sp_selfcheck": inner.get("selfcheck"),
        "sp_terminal_scope": "root_k",
        "target_terminal_count": target_terminal_count,
        "root_scope_oracle_defect": bool(root_scope_oracle_defect and args.mode == "child-stop"),
    }

    t_click = inner.get("t_stop")
    t_ui_root = inner.get("t_ui")
    flips = inner.get("flips") or {}
    t_ui_first_nonroot, first_nonroot_id = _first_nonroot_flip(flips, root_id)
    # ORACLE-V4: `t_ui_root` is the ONLY root t_ui. The first-nonroot fallback is kept as an
    # explicit NON-KPI contrast (`t_ui_policy=first_nonroot`, `t_ui_is_root=false`); it must
    # never be quoted as the root terminal time.
    if args.mode == "child-stop":
        t_ui = t_ui_root
        tui_policy = "watch_id"
    elif t_ui_root is not None:
        t_ui = t_ui_root
        tui_policy = "root"
    elif t_ui_first_nonroot is not None:
        t_ui = t_ui_first_nonroot
        tui_policy = "first_nonroot"
    else:
        t_ui = None
        tui_policy = "none"

    sel = TT.select_t_main(capture, target_ids, args.mode, t_click,
                           store_records=store_flat.get("records"))
    metrics = TT.decompose(t_click, t_ui, sel.get("value"))
    rec.update({
        "t_click": t_click,
        "t_ui": t_ui,
        "t_ui_root": t_ui_root,
        "t_ui_is_root": (tui_policy == "root"),
        "non_kpi_contrast": (tui_policy == "first_nonroot"),
        "t_ui_first_nonroot": t_ui_first_nonroot,
        "t_ui_first_nonroot_id": first_nonroot_id,
        "t_ui_policy": tui_policy,
        "pending_root_marker": bool(args.mode == "root-stop" and t_ui_root is None
                                    and t_ui_first_nonroot is not None),
        "t_main": sel.get("value"),
        "t_main_source": sel.get("source"),
        "t_main_null_reason": sel.get("null_reason"),
        "t_main_candidates": sel.get("candidates"),
        "t_main_from_store": bool(sel.get("source") == "terminal_record_store.confirmedAt"),
        "target_ids": target_ids,
        "click_match": _pick_click(capture, t_click),
        "metrics": metrics,
    })

    # R17-A3 W11: read the per-session commit mark (read-only; does not change A_main/B_render).
    commit_mark = TT.select_commit_mark(capture, target_ids)
    dom_decomp = TT.decompose_dom(t_ui, commit_mark)
    rec["commit_mark"] = commit_mark
    rec["D_commit"] = commit_mark.get("D_commit")
    rec["D_DOM"] = dom_decomp

    lease_rows = []
    for snap in lease_bucket:
        lease_rows.extend(snap.get("rows") or [])
    ttls = [r.get("ttl_ms") for r in lease_rows if isinstance(r.get("ttl_ms"), int)]
    rec["leases_at_gate"] = {
        "polls": len(lease_bucket),
        "rows_n": len(lease_rows),
        "max_ttl_ms": (max(ttls) if ttls else None),
        "ttl_gt_30000": (max(ttls) > 30000 if ttls else None),
        "samples": lease_rows[-8:],
    }

    identity_ok = bool((metrics.get("identity") or {}).get("ok"))
    tmain_ok = isinstance(rec["t_main"], (int, float))
    tui_ok = isinstance(rec["t_ui"], (int, float))
    rec["instrument"] = {"capture_present": bool(capture.get("present")),
                         "t_main_present": tmain_ok, "t_ui_present": tui_ok,
                         "identity_ok": identity_ok}
    rec["product_kpi"] = {
        "definition": "click stop -> root terminal DOM visible (t_ui_root)",
        "valid": bool(args.mode == "root-stop" and t_ui_root is not None
                      and identity_ok and tmain_ok and rec.get("inner_verdict") == "PASS"),
        "t_ui_root": t_ui_root,
        "null_reason": (None if (t_ui_root is not None or args.mode != "root-stop")
                        else "root_no_terminal_dom(awaiting A2-1 root marker)"),
        "operationalised": ("t_ui = first non-root terminal DOM flip" if tui_policy == "first_nonroot"
                            else "t_ui = root terminal DOM flip" if tui_policy == "root"
                            else "t_ui = watch-id terminal DOM flip"),
    }

    if rec.get("inner_verdict") == "BLOCKED":
        rec.update(verdict="BLOCKED", reason=rec.get("inner_reason") or "inner_blocked")
    elif tmain_ok and tui_ok and identity_ok:
        suffix = ""
        if rec["oracle_scope"]["root_scope_oracle_defect"]:
            if target_terminal_count == 1:
                suffix = ";sp_oracle_scope_defect(root)_target_terminal=1"
            else:
                rec.update(verdict="UNDECIDABLE",
                           reason="target_terminal_count=%s(expected 1; SP oracle checked root)"
                                  % target_terminal_count)
                return rec
        if rec.get("pending_root_marker"):
            suffix += "_pending_root_marker"
        rec.update(verdict="PASS", reason="timing_decomposed" + suffix)
    elif not tmain_ok:
        rec.update(verdict="UNDECIDABLE",
                   reason="t_main_missing:%s" % (rec.get("t_main_null_reason") or "unknown"))
    elif not tui_ok:
        rec.update(verdict="UNDECIDABLE", reason="t_ui_missing")
    else:
        rec.update(verdict="FAIL", reason="identity_violation")
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case-id", default="w7-timing")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--mode", default="root-stop", choices=["root-stop", "child-stop"])
    ap.add_argument("--preboot-c2", default="none", choices=["on", "off", "none"])
    ap.add_argument("--order-index", type=int, default=0)
    ap.add_argument("--leaf-ping-n", type=int, default=10)
    args = ap.parse_args()
    t0 = time.monotonic()
    try:
        rec = asyncio.run(asyncio.wait_for(run(args), timeout=TOTAL_WALL_S))
    except asyncio.TimeoutError:
        rec = {"case_id": args.case_id, "verdict": "UNDECIDABLE",
               "reason": "timing_decomp_total_wall_exceeded_%ss" % TOTAL_WALL_S}
    except Exception as exc:  # noqa: BLE001
        rec = {"case_id": args.case_id, "verdict": "UNDECIDABLE",
               "reason": "%s:%s" % (type(exc).__name__, str(exc)[:300]),
               "traceback": traceback.format_exc()[-1500:]}
    rec["wall_actual_s"] = round(time.monotonic() - t0, 3)
    os.makedirs(args.out_dir, exist_ok=True)
    path = os.path.join(args.out_dir, "timing_decomp.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)
    m = rec.get("metrics") or {}
    print(json.dumps({"case_id": args.case_id, "verdict": rec.get("verdict"),
                      "reason": rec.get("reason"), "gate": rec.get("gate"),
                      "t_click": rec.get("t_click"), "t_main": rec.get("t_main"),
                      "t_main_source": rec.get("t_main_source"), "t_ui": rec.get("t_ui"),
                      "A_main": m.get("A_main"), "B_render": m.get("B_render"),
                      "D_total": m.get("D_total"),
                      "D_commit": rec.get("D_commit"),
                      "D_DOM": (rec.get("D_DOM") or {}).get("D_DOM"),
                      "commit_seq": (rec.get("commit_mark") or {}).get("commit_seq"),
                      "identity_ok": (m.get("identity") or {}).get("ok"),
                      "out": path}, ensure_ascii=True))
    return 0 if rec.get("verdict") == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
