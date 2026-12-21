# -*- coding: utf-8 -*-
"""R17-A W3 · paired stop measurement (C0 = C2 OFF / C2 = product default ON).

Wraps the W2 stop-pilot (`test_reports/r17/_harness/stop_pilot_r17.py`) WITHOUT modifying it:
  * pre-boot C2 override via CDP `Page.addScriptToEvaluateOnNewDocument` + `Page.reload`
    (per case; never post-hoc `Runtime.evaluate`, which would pollute the sample);
  * records `c2_state`, `order_index`, reload instrument self-check (timeOrigin change +
    navigation type) and red-first evidence for the C2 predicate;
  * delegates gate/stop/metrics to stop_pilot (same code path W2 validated).

Writes only under test_reports/r17/paired/** (this file lives there). Product code is read-only.

Walls: TOTAL_WALL_S<=112 (adapter case 120), STEP_WALL_S=30, reload budget 25s.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
import traceback

ROOT = r"D:\eureka_agent"
HERE = os.path.dirname(os.path.abspath(__file__))
HARNESS = os.path.join(ROOT, "test_reports", "r17", "_harness")
for p in (HARNESS, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import stop_pilot_r17 as SP  # noqa: E402
import f02deep_common_r17 as L  # noqa: E402

TOTAL_WALL_S = 112.0
SP_INNER_WALL_S = 72.0
RELOAD_WALL_S = 25.0
STEP_WALL_S = 30.0

PREBOOT_SRC = ("globalThis.__eureka_c2=%s;"
               "globalThis.__eureka_c2_preboot=true;")

ATTRS_JS = r"""(()=>{const ids=%s;const out={};
 for(const id of ids){const e=document.querySelector('[data-cluster-node="'+id+'"],[data-cluster-render-node="'+id+'"]');
  out[id]=e?{state:e.getAttribute('data-cluster-state')||e.getAttribute('data-state')||null,
             terminated:e.getAttribute('data-cluster-terminated'),
             text:String(e.textContent||'').trim().slice(0,40)}:null;}
 return out;})()"""

STATE_JS = ("(()=>({flag:(typeof globalThis.__eureka_c2==='undefined'?null:globalThis.__eureka_c2),"
            "pre:!!globalThis.__eureka_c2_preboot,"
            "ready:document.readyState,href:location.href,"
            "to:performance.timeOrigin,"
            "nav:(performance.getEntriesByType&&performance.getEntriesByType('navigation')[0]||{}).type||null}))()")


class C2PredicateError(AssertionError):
    pass


def assert_preboot(observed: dict, expected: str) -> None:
    """Discriminating predicate (red-first target): flag must equal requested value AND
    must have been installed at document-start (pre=True) before app scripts."""
    flag = observed.get("flag")
    if flag != expected:
        raise C2PredicateError("c2 flag %r != requested %r" % (flag, expected))
    if not observed.get("pre"):
        raise C2PredicateError("c2 preboot marker absent (override not installed pre-boot)")


def red_first_c2() -> dict:
    """Run the predicate against a counterfactual (expect AssertionError) then a positive
    value (expect pass) -- proves the predicate can go red, not just green."""
    good = {"flag": "off", "pre": True}
    bad = {"flag": "on", "pre": True}
    red = False
    try:
        assert_preboot(bad, "off")
    except C2PredicateError:
        red = True
    green = True
    try:
        assert_preboot(good, "off")
    except C2PredicateError:
        green = False
    return {"predicate": "c2_flag==requested AND preboot_marker",
            "red_raised": red, "green_passed": green, "pair_ok": bool(red and green)}


async def preboot_c2(cdp, value: str) -> dict:
    """Install the C2 override before any app script runs, then reload and verify.

    Instrument self-check: `performance.timeOrigin` MUST change across the reload and the
    navigation type MUST be 'reload' -- otherwise the observation action did not happen.
    """
    before = await cdp.eval(STATE_JS, timeout=8) or {}
    src = PREBOOT_SRC % json.dumps(value)
    added = await cdp.cmd("Page.addScriptToEvaluateOnNewDocument", {"source": src}, timeout=8)
    ident = (added or {}).get("identifier")
    await cdp.cmd("Page.reload", {"ignoreCache": True}, timeout=10)
    end = time.monotonic() + RELOAD_WALL_S
    after = {}
    while time.monotonic() < end:
        await asyncio.sleep(0.3)
        try:
            after = await cdp.eval(STATE_JS, timeout=5) or {}
        except Exception:  # noqa: BLE001  (page mid-navigation)
            after = {}
            continue
        if after.get("ready") == "complete" and after.get("flag") is not None:
            break
    reloaded = (before.get("to") is not None and after.get("to") is not None
                and float(after["to"]) != float(before["to"]))
    out = {"requested": value, "script_id": ident,
           "before": {"timeOrigin": before.get("to"), "nav": before.get("nav")},
           "after": {"timeOrigin": after.get("to"), "nav": after.get("nav"),
                     "flag": after.get("flag"), "pre": after.get("pre"),
                     "ready": after.get("ready"), "href": after.get("href")},
           "reload_observed": bool(reloaded and after.get("nav") == "reload")}
    # red-first on the live observed value as well (counterfactual expectation)
    try:
        assert_preboot(after, "on" if value == "off" else "off")
        out["live_red_ok"] = False
    except C2PredicateError:
        out["live_red_ok"] = True
    try:
        assert_preboot(after, value)
        out["live_green_ok"] = True
    except C2PredicateError as exc:
        out["live_green_ok"] = False
        out["live_green_error"] = str(exc)
    out["ok"] = bool(out["reload_observed"] and out["live_red_ok"] and out["live_green_ok"])
    return out


async def run(args) -> dict:
    rec = {"schema": "r17.w3.paired_stop.v1", "case_id": args.case_id,
           "c2_state": args.c2, "order_index": args.order_index,
           "mode": args.mode, "leaf_ping_n": int(args.leaf_ping_n),
           "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "red_first_c2": red_first_c2(), "verdict": None, "reason": ""}

    async with L.C.Cdp() as cdp:
        pre = await asyncio.wait_for(preboot_c2(cdp, args.c2), timeout=RELOAD_WALL_S + 8)
    rec["preboot"] = pre
    if not (rec["red_first_c2"].get("pair_ok") and pre.get("ok")):
        rec.update(verdict="UNDECIDABLE", reason="c2_override_not_established")
        return rec

    # Let the reloaded renderer settle before the W2 flow drives it.
    await asyncio.sleep(1.5)

    SP.TOTAL_WALL_S = SP_INNER_WALL_S
    ns = argparse.Namespace(case_id=args.case_id, mode=args.mode,
                            leaf_ping_n=int(args.leaf_ping_n),
                            arm="clean", out_dir=args.out_dir)
    try:
        inner = await asyncio.wait_for(SP.run(ns), timeout=SP_INNER_WALL_S + 15)
    except asyncio.TimeoutError:
        inner = {"verdict": "UNDECIDABLE", "reason": "inner_stop_pilot_wall_exceeded"}
    except Exception as exc:  # noqa: BLE001
        inner = {"verdict": "UNDECIDABLE",
                 "reason": "%s:%s" % (type(exc).__name__, str(exc)[:300]),
                 "traceback": traceback.format_exc()[-1200:]}
    rec["inner"] = inner
    rec["verdict"] = inner.get("verdict")
    rec["reason"] = inner.get("reason")
    rec["t_stop"] = inner.get("t_stop")
    rec["t_ui"] = inner.get("t_ui")
    rec["D_total"] = inner.get("D_total")
    rec["node_count_at_stop"] = inner.get("node_count_at_stop")
    rec["label_count_at_stop"] = inner.get("label_count_at_stop")
    rec["selfcheck"] = inner.get("selfcheck")
    rec["root"] = inner.get("root")
    rec["terminal"] = inner.get("terminal")
    rec["dom_flip"] = inner.get("dom_flip")

    # Derived terminal-visibility metrics (explicitly labelled; the fixed KPI stays
    # `D_total` = root watch). Root-stop aborts the ROOT turn; the root node itself may
    # carry no terminal DOM state (root == main session). Record descendant flips so the
    # KPI-semantics gap is measurable, never silently substituted.
    flips = inner.get("flips") or {}
    ts = inner.get("t_stop")
    ids = inner.get("ids_at_stop") or []
    derived = {"root_flip": bool((inner.get("dom_flip") or {}).get("root")),
               "flip_count": len(flips),
               "descendant_flip_count": len([i for i in flips if i != (inner.get("root") or {}).get("cherry")]),
               "kpi_root_t_ui": inner.get("t_ui")}
    if ts is not None and flips:
        root_id = (inner.get("root") or {}).get("cherry")
        desc = {k: v for k, v in flips.items() if k != root_id and v is not None}
        if desc:
            derived["first_descendant_t_ui"] = min(desc.values())
            derived["last_descendant_t_ui"] = max(desc.values())
            derived["D_total_first_descendant_ms"] = round(float(min(desc.values())) - float(ts), 1)
            derived["D_total_last_descendant_ms"] = round(float(max(desc.values())) - float(ts), 1)
    rec["derived_visibility"] = derived

    # Post-stop DOM attribute snapshot: direct evidence of which nodes actually carry a
    # terminal DOM state (instrument readback, read-only).
    try:
        async with L.C.Cdp() as cdp2:
            rec["dom_states_after_stop"] = await cdp2.eval(ATTRS_JS % json.dumps(ids), timeout=8)
    except Exception as exc:  # noqa: BLE001
        rec["dom_states_after_stop"] = {"error": "%s:%s" % (type(exc).__name__, str(exc)[:160])}
    return rec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", default="clean", choices=["clean", "storm"])
    ap.add_argument("--case-id", default="w3-paired")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--mode", default="root-stop", choices=["root-stop", "child-stop"])
    ap.add_argument("--leaf-ping-n", type=int, default=12)
    ap.add_argument("--c2", choices=["on", "off"], required=True)
    ap.add_argument("--order-index", type=int, default=0)
    args = ap.parse_args()
    t0 = time.monotonic()
    try:
        rec = asyncio.run(asyncio.wait_for(run(args), timeout=TOTAL_WALL_S))
    except asyncio.TimeoutError:
        rec = {"case_id": args.case_id, "c2_state": args.c2,
               "order_index": args.order_index, "verdict": "UNDECIDABLE",
               "reason": "probe_total_wall_exceeded_%ss" % TOTAL_WALL_S}
    except Exception as exc:  # noqa: BLE001
        rec = {"case_id": args.case_id, "c2_state": args.c2,
               "order_index": args.order_index, "verdict": "UNDECIDABLE",
               "reason": "%s:%s" % (type(exc).__name__, str(exc)[:300]),
               "traceback": traceback.format_exc()[-1500:]}
    rec["wall_actual_s"] = round(time.monotonic() - t0, 3)
    os.makedirs(args.out_dir, exist_ok=True)
    path = os.path.join(args.out_dir, "paired_stop.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"case_id": args.case_id, "c2_state": args.c2,
                      "order_index": args.order_index, "verdict": rec.get("verdict"),
                      "reason": rec.get("reason"), "t_ui": rec.get("t_ui"),
                      "D_total": rec.get("D_total"), "out": path}, ensure_ascii=True))
    return 0 if rec.get("verdict") == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
