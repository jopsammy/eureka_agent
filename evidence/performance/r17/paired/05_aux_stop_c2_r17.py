# -*- coding: utf-8 -*-
"""R17-A W3 · AUXILIARY arm, C2=C0 (pre-boot override) -- NOT the product KPI.

Wraps `02_child_stop_r17.py` (auxiliary_child_stop) with:
  * pre-boot C2 override (`globalThis.__eureka_c2='off'`) via CDP
    `Page.addScriptToEvaluateOnNewDocument` + `Page.reload` (never post-hoc);
  * records `c2_state`, `preboot` (reload self-check + live RED/GREEN);
  * post-process: `layout_hash`, terminated-node `depth`/after-state, `terminated_node_id`.

The aux arm is explicitly `auxiliary_child_stop`: child terminate is NOT the product KPI
(spec §3). Writes only under test_reports/r17/paired/**.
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
HARNESS = os.path.join(ROOT, "test_reports", "r17", "_harness")
for p in (HARNESS, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import tui_predicate_r17 as T  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "child_stop_aux", os.path.join(HERE, "02_child_stop_r17.py"))
A = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(A)

# IMPORTANT: load the aux module (and thus build_tree_r17, which sets F34_KERNEL_BASE)
# BEFORE importing the common module, otherwise L.KERNEL falls back to 127.0.0.1:4096.
import f02deep_common_r17 as L  # noqa: E402

TOTAL_WALL_S = 112.0
A_INNER_WALL_S = 82.0
RELOAD_WALL_S = 25.0

PREBOOT_SRC = ("globalThis.__eureka_c2=%s;"
               "globalThis.__eureka_c2_preboot=true;")
STATE_JS = ("(()=>({flag:(typeof globalThis.__eureka_c2==='undefined'?null:globalThis.__eureka_c2),"
            "pre:!!globalThis.__eureka_c2_preboot,"
            "ready:document.readyState,href:location.href,"
            "to:performance.timeOrigin,"
            "nav:(performance.getEntriesByType&&performance.getEntriesByType('navigation')[0]||{}).type||null}))()")
ATTRS_JS = r"""(()=>{const ids=%s;const out={};
 for(const id of ids){const e=document.querySelector('[data-cluster-node="'+id+'"],[data-cluster-render-node="'+id+'"]');
  out[id]=e?{state:e.getAttribute('data-cluster-state')||e.getAttribute('data-state')||null,
             terminated:e.getAttribute('data-cluster-terminated'),
             depth:e.getAttribute('data-cluster-depth')}:null;}
 return out;})()"""


class C2PredicateError(AssertionError):
    pass


def assert_preboot(observed, expected):
    if observed.get("flag") != expected:
        raise C2PredicateError("c2 flag %r != %r" % (observed.get("flag"), expected))
    if not observed.get("pre"):
        raise C2PredicateError("preboot marker absent")


async def preboot_c2(cdp, value):
    before = await cdp.eval(STATE_JS, timeout=8) or {}
    added = await cdp.cmd("Page.addScriptToEvaluateOnNewDocument",
                          {"source": PREBOOT_SRC % json.dumps(value)}, timeout=8)
    await cdp.cmd("Page.reload", {"ignoreCache": True}, timeout=10)
    end = time.monotonic() + RELOAD_WALL_S
    after = {}
    while time.monotonic() < end:
        await asyncio.sleep(0.3)
        try:
            after = await cdp.eval(STATE_JS, timeout=5) or {}
        except Exception:  # noqa: BLE001
            continue
        if after.get("ready") == "complete" and after.get("flag") is not None:
            break
    reloaded = (before.get("to") is not None and after.get("to") is not None
                and float(after["to"]) != float(before["to"]))
    out = {"requested": value, "script_id": (added or {}).get("identifier"),
           "before": {"timeOrigin": before.get("to"), "nav": before.get("nav")},
           "after": {"timeOrigin": after.get("to"), "nav": after.get("nav"),
                     "flag": after.get("flag"), "pre": after.get("pre")},
           "reload_observed": bool(reloaded and after.get("nav") == "reload")}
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


async def postprocess(rec):
    ids = rec.get("ids_at_stop") or []
    rec["layout_hash"] = T.layout_hash(ids, rec.get("label_count_at_stop"))
    rec["terminated_node_id"] = rec.get("child_stop_target")
    try:
        async with L.C.Cdp() as cdp:
            snap = await cdp.eval(ATTRS_JS % json.dumps(ids), timeout=8) or {}
    except Exception as exc:  # noqa: BLE001
        snap = {"error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}
    rec["dom_states_after_stop"] = snap
    tgt = rec.get("child_stop_target")
    node = snap.get(tgt) if isinstance(snap, dict) else None
    rec["terminated_depth"] = (node or {}).get("depth")
    rec["terminated_state_after"] = (node or {}).get("state")


async def inject_hardened(cdp, text):
    """Native-setter injection + real send-control click.

    `Input.insertText` + CDP Enter proved flaky after a pre-boot reload (React state not
    synced -> Enter swallowed; D-T2 class). The product's send control is
    `i.icon-ic_send[aria-label=发送]`; its `aria-disabled` reflects the React state, so it
    doubles as the state-sync oracle.
    """
    SET = ("(()=>{const text=%s;const ts=[...document.querySelectorAll('textarea')];"
           "const t=ts.find(x=>{const p=x.getAttribute('placeholder')||'';return p.indexOf('输入消息')>=0||p.indexOf('消息')>=0;})||ts[0];"
           "if(!t)return {ok:false,reason:'no_textarea'};t.focus();"
           "const d=Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value');"
           "d.set.call(t,'');t.dispatchEvent(new Event('input',{bubbles:true}));"
           "d.set.call(t,text);t.dispatchEvent(new Event('input',{bubbles:true}));"
           "const s=document.querySelector('i.icon-ic_send')||document.querySelector('[aria-label=\"发送\"]')||document.querySelector('[aria-label=\"Send\"]');"
           "return {ok:true,len:t.value.length,sendDisabled:s?s.getAttribute('aria-disabled'):null};})()"
           % json.dumps(text))
    CLICK = ("(()=>{const s=document.querySelector('i.icon-ic_send')||document.querySelector('[aria-label=\"发送\"]')||document.querySelector('[aria-label=\"Send\"]');"
             "if(!s)return {ok:false,reason:'no_send_control'};"
             "if(s.getAttribute('aria-disabled')==='true')return {ok:false,reason:'send_disabled'};"
             "s.click();return {ok:true,aria:s.getAttribute('aria-label')};})()")
    last = {"ok": False}
    for attempt in range(3):
        try:
            st = await cdp.eval(SET, timeout=20) or {}
            if not st.get("ok"):
                last = {"ok": False, "stage": "set", "detail": st, "attempt": attempt}
                await asyncio.sleep(0.5)
                continue
            await asyncio.sleep(0.3)
            clk = await cdp.eval(CLICK, timeout=10) or {}
            await asyncio.sleep(0.8)
            after = await cdp.eval(L.C.COMPOSER_STATE_JS, timeout=10) or {}
            ok = after.get("value_empty") is not False
            last = {"ok": ok, "via": "native_setter+send_click", "set": st, "click": clk,
                    "after": after, "attempt": attempt}
            if ok:
                return last
            # fallback: Enter via in-page KeyboardEvent (state is synced by the setter)
            await cdp.eval("(()=>{const t=[...document.querySelectorAll('textarea')][0];"
                           "if(!t)return false;t.focus();"
                           "t.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',code:'Enter',keyCode:13,which:13,bubbles:true}));"
                           "return true;})()", timeout=10)
            await asyncio.sleep(0.8)
            after2 = await cdp.eval(L.C.COMPOSER_STATE_JS, timeout=10) or {}
            if after2.get("value_empty") is not False:
                last.update({"ok": True, "via": "native_setter+enter", "after": after2})
                return last
            last["after2"] = after2
        except Exception as exc:  # noqa: BLE001
            last = {"ok": False, "error": "inject_exc:%s" % str(exc)[:120], "attempt": attempt}
        await asyncio.sleep(0.5)
    return last


async def run(args):
    rec = {"schema": "r17.w3.aux_c0.v1", "case_id": args.case_id,
           "arm": "clean", "arm_kind": "auxiliary_child_stop", "not_product_kpi": True,
           "mode": args.mode, "c2_state": args.c2, "leaf_ping_n": int(args.leaf_ping_n),
           "ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "verdict": None, "reason": ""}
    async with L.C.Cdp() as cdp:
        pre = await asyncio.wait_for(preboot_c2(cdp, args.c2), timeout=RELOAD_WALL_S + 8)
    rec["preboot"] = pre
    if not pre.get("ok"):
        rec.update(verdict="UNDECIDABLE", reason="c2_override_not_established")
        return rec
    await asyncio.sleep(1.5)
    # After a reload the renderer may restore an old composer draft; a non-empty draft
    # makes the native-setter injection a no-op (W2 D-T4 class). Clear + verify first.
    CLEAR_JS = ("(()=>{const ts=[...document.querySelectorAll('textarea')];"
                "const t=ts[ts.length-1];if(!t)return {ok:false,reason:'no_textarea'};"
                "const d=Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value');"
                "d.set.call(t,'');t.dispatchEvent(new Event('input',{bubbles:true}));t.focus();"
                "return {ok:true,len:t.value.length};})()")
    clears = []
    for _ in range(3):
        try:
            async with L.C.Cdp() as cdp0:
                c = await cdp0.eval(CLEAR_JS, timeout=6) or {}
        except Exception as exc:  # noqa: BLE001
            c = {"ok": False, "error": "%s:%s" % (type(exc).__name__, str(exc)[:100])}
        clears.append(c)
        if c.get("ok") and int(c.get("len") or 0) == 0:
            break
        await asyncio.sleep(0.4)
    rec["composer_clear"] = clears
    # Wrapper-level warm-up: the kernel API can be momentarily slow right after a renderer
    # reload; probe it (bounded, <=3 tries) BEFORE the aux preflight so a transient 8s
    # timeout is not misread as a hard BLOCKED. No product state is touched.
    warm = []
    for _ in range(3):
        stat = L.http_json("GET", L.KERNEL + "/session" + L.ROOT_QUERY, timeout=8)
        warm.append(int(stat.get("code") or 0))
        if warm[-1] == 200:
            break
        await asyncio.sleep(2.0)
    rec["kernel_warmup_codes"] = warm
    A.TOTAL_WALL_S = A_INNER_WALL_S
    A.P.inject_robust = inject_hardened
    ns = argparse.Namespace(case_id=args.case_id, mode=args.mode,
                            leaf_ping_n=int(args.leaf_ping_n), arm="clean",
                            out_dir=args.out_dir)
    try:
        inner = await asyncio.wait_for(A.run(ns), timeout=A_INNER_WALL_S + 15)
    except asyncio.TimeoutError:
        inner = {"verdict": "UNDECIDABLE", "reason": "inner_aux_wall_exceeded"}
    except Exception as exc:  # noqa: BLE001
        inner = {"verdict": "UNDECIDABLE",
                 "reason": "%s:%s" % (type(exc).__name__, str(exc)[:300]),
                 "traceback": traceback.format_exc()[-1200:]}
    rec["inner"] = inner
    for k in ("verdict", "reason", "t_stop", "t_ui", "D_total",
              "node_count_at_stop", "label_count_at_stop", "busy_n_at_stop",
              "terminal", "dom_flip", "selfcheck", "read", "observer",
              "child_stop_target", "child_stop_target_kernel", "ids_at_stop"):
        rec[k] = inner.get(k)
    rec["terminal_count"] = (inner.get("terminal") or {}).get("count")
    rec["commit_seq"] = ((inner.get("selfcheck") or {}).get("commit_seq")
                         or {"value": None, "null_reason": "product_seq_mark_absent"})
    if rec.get("verdict") == "PASS":
        await postprocess(rec)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", default="clean", choices=["clean", "storm"])
    ap.add_argument("--case-id", default="w3-aux-c0")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--mode", default="child-stop", choices=["root-stop", "child-stop"])
    ap.add_argument("--leaf-ping-n", type=int, default=1)
    ap.add_argument("--c2", choices=["on", "off"], required=True)
    args = ap.parse_args()
    t0 = time.monotonic()
    try:
        rec = asyncio.run(asyncio.wait_for(run(args), timeout=TOTAL_WALL_S))
    except asyncio.TimeoutError:
        rec = {"case_id": args.case_id, "c2_state": args.c2, "verdict": "UNDECIDABLE",
               "reason": "probe_total_wall_exceeded_%ss" % TOTAL_WALL_S}
    except Exception as exc:  # noqa: BLE001
        rec = {"case_id": args.case_id, "c2_state": args.c2, "verdict": "UNDECIDABLE",
               "reason": "%s:%s" % (type(exc).__name__, str(exc)[:300]),
               "traceback": traceback.format_exc()[-1500:]}
    rec["wall_actual_s"] = round(time.monotonic() - t0, 3)
    os.makedirs(args.out_dir, exist_ok=True)
    path = os.path.join(args.out_dir, "aux_stop.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"case_id": args.case_id, "c2_state": args.c2,
                      "verdict": rec.get("verdict"), "reason": rec.get("reason"),
                      "D_total": rec.get("D_total"), "out": path}, ensure_ascii=True))
    return 0 if rec.get("verdict") == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
