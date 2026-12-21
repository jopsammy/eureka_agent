# -*- coding: utf-8 -*-
"""R16.5 C4 -- replay ONE R13.5 terminal/idle case into the CURRENT dev-68 stack.

Role: R16.5 leaf N4e (C4 replay leaf). New file (N2 harness files untouched).

Mechanism (renderer-consumption-boundary replay; no product code, no main/bridge/kernel writes):
  * reuse the N2 probe (probe_r165) for: CDP attach, real delegated child creation,
    tree-node anchor, MutationObserver terminal flip, product f02 marks.
  * ONLY replace the probe's stop-confirm click (`CONFIRM`) with a P1 injection:
    window.dispatchEvent(new CustomEvent('eureka:cluster-terminal', {detail}))
    -- the same production consumer boundary the product's own terminal path uses.
  * the injected payload vocabulary comes from the paired R13.5 case
    (truth.db session.terminal reason + frame_delta.log idle); `endedAt` is the replay
    delivery instant (the recorded 2026-11-14 value cannot be applied to the current
    run: rememberTerminalFact would mark it superseded as a prior run).
  * P2 (subagentStateRegistry.ingestKernelEvent) is NOT reachable from CDP (module-local
    singleton, not exposed on window): recorded as idle_not_replayed + reason, never faked.

Metrics are the C3 faces read from the product's own marks:
  D_DOM_MO = t_ui - t_commit ; D_DOM_paint = t_paint - t_commit ; D_commit = t_commit - t_store_post
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import time

ROOT = pathlib.Path(r"D:\eureka_agent")
R165 = ROOT / "test_reports" / "r16_5"
HERE = R165 / "_harness"
ARMS_C4 = R165 / "arms" / "C4"
CASES = ARMS_C4 / "cases"
OUT_ROOT = ARMS_C4 / "out"
DEV_LOG = ARMS_C4 / "logs" / "dev68_stdout.log"
KERNEL_DB = ARMS_C4 / "kernel-data" / "truth_eureka.db"
CHERRY_DB = ARMS_C4 / "userData" / "Data" / "agents.db"
REPLAY_JSON = ARMS_C4 / "replay" / "r13_5_replay_cases.json"

NO_WINDOW = 0x08000000
SHARED_EXPECT = {"23336": 9568, "8770": 19076}
INSTANCE_PORTS = (5241, 9401, 23401, 8778, 23340)

# ---- env must be set BEFORE importing probe -> f02deep_common reads it at import ----
os.environ.setdefault("F34_KERNEL_BACKEND", "prokaryon")
os.environ.setdefault("F34_KERNEL_BASE", "http://127.0.0.1:23340")
os.environ.setdefault("F34_KERNEL_DB", str(KERNEL_DB))
os.environ.setdefault("R9_CDP_PORT", "9401")
os.environ.setdefault("R9_VITE_PORT", "5241")
os.environ.setdefault("R13_OUT", str(OUT_ROOT))
os.environ.setdefault("R13_FRAME_LOG", str(DEV_LOG))
os.environ.setdefault("R155F_ARM", "C4")
os.environ.setdefault("R155F_AGENTS_DB", str(CHERRY_DB))
_np = (os.environ.get("NO_PROXY") or os.environ.get("no_proxy") or "")
for _h in ("127.0.0.1", "localhost"):
    if _h not in _np:
        _np = (_np + "," + _h) if _np else _h
os.environ["NO_PROXY"] = _np
os.environ["no_proxy"] = _np

if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import probe_r165 as P  # noqa: E402  (import after env is set)

REPLAY_JS = r"""(()=>{try{
 const ids=(window.__f02&&window.__f02.ids)||[];
 const id=ids[0]; if(!id)return {ok:false,reason:'no_target_id'};
 const P=__PAYLOAD__;
 window.__f02m={}; try{globalThis.__f02TermId=null;}catch(_){}
 const now=()=>performance.timeOrigin+performance.now();
 const ti=now();
 try{window.dispatchEvent(new CustomEvent('eureka:cluster-terminal',{detail:{id:id,state:'running',endedAt:new Date(ti).toISOString()}}));}catch(_){}
 const m0=window.__f02m||{};
 const neg=!!(((m0.evt)||{})[id]!=null);
 const tv=now();
 const detail={id:id,state:P.state||'cancelled',endedAt:new Date(tv).toISOString(),
               reasonCode:P.reasonCode||'interrupted',scope:'node',actor:'replay',
               replayCase:P.case||null};
 try{window.dispatchEvent(new CustomEvent('eureka:cluster-terminal',{detail:detail}));}
 catch(e){return {ok:false,reason:'dispatch_error:'+String(e),neg_invalid_state_created_evt:neg};}
 const m1=window.__f02m||{};
 window.__c4_last={id:id,t:tv,state:detail.state,case:P.case||null,dispatched:true};
 return {ok:true,decide:tv,disabled:false,id:id,state:detail.state,
         neg_invalid_state_created_evt:neg,
         valid_state_created_evt:!!(((m1.evt)||{})[id]!=null)};}catch(e){
 return {ok:false,reason:'replay_exception:'+String(e)};}})()"""

NOOP_C3_ARM = "(()=>({ok:false,reason:'no_click_in_replay'}))()"


def read_json(path, default=None):
    try:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def write_json(path, payload):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = str(path) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1, default=str)
    os.replace(tmp, str(path))


def num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def metric(a, b, an, bn):
    a, b = num(a), num(b)
    if a is None or b is None:
        miss = []
        if a is None:
            miss.append("missing_" + an)
        if b is None:
            miss.append("missing_" + bn)
        return {"value": None, "null_reason": "+".join(miss)}
    return {"value": round(a - b, 1), "null_reason": None}


def port_owners():
    try:
        import psutil
    except Exception:  # noqa: BLE001
        return {}
    out = {}
    try:
        for c in psutil.net_connections(kind="inet"):
            if c.laddr and c.status == psutil.CONN_LISTEN:
                out.setdefault(str(c.laddr.port), set()).add(c.pid)
    except Exception:  # noqa: BLE001
        return {}
    return {k: sorted(v) for k, v in out.items()}


def owner_check(before, after):
    ok = True
    detail = {"shared_before": {}, "shared_after": {}, "instance_after": {}}
    for port, pid in SHARED_EXPECT.items():
        b = before.get(port) or []
        a = after.get(port) or []
        detail["shared_before"][port] = b
        detail["shared_after"][port] = a
        if pid not in a or b != a:
            ok = False
    for p in INSTANCE_PORTS:
        d = after.get(str(p)) or []
        detail["instance_after"][str(p)] = d
        if not d:
            ok = False
    detail["ok"] = ok
    return detail


def postprocess(timeline, case):
    s = ((timeline or {}).get("samples") or [{}])[0]
    marks = s.get("marks") or {}
    cid = s.get("child_cherry")
    ck = s.get("child_kernel")
    t_commit = P._mark_of(marks, "commit", cid)
    t_store_pre = P._mark_of(marks, "store_pre", cid)
    t_store_post = P._mark_of(marks, "store_post", cid)
    t_evt = P._mark_of(marks, "evt", cid)
    t_paint = P._mark_of(marks, "paint", cid)
    t_ui = num(s.get("t_ui"))
    confirm = s.get("confirm") or {}
    d_dom_mo = metric(t_ui, t_commit, "t_ui", "t_commit")
    d_dom_paint = metric(t_paint, t_commit, "t_paint", "t_commit")
    d_commit = metric(t_commit, t_store_post, "t_commit", "t_store_post")
    obs_hits = s.get("observer_hits")
    if not isinstance(obs_hits, int):
        obs_hits = ((s.get("read") or {}).get("hits") or {}).get(cid)
    mo_hits_gt0 = isinstance(obs_hits, int) and obs_hits > 0
    echo_ok = (bool(confirm.get("ok")) and confirm.get("id") == cid
               and confirm.get("state") == case.get("terminal_state")
               and confirm.get("neg_invalid_state_created_evt") is False
               and confirm.get("valid_state_created_evt") is True)
    required = {
        "mo_hits_gt0": mo_hits_gt0,
        "evt_ingress_present": t_evt is not None,
        "store_post_present": t_store_post is not None,
        "commit_observed": t_commit is not None,
        "t_ui_present": t_ui is not None,
        "inject_echo_ok": echo_ok,
        "negative_vocabulary_rejected": confirm.get("neg_invalid_state_created_evt") is False,
    }
    selfcheck_ok = all(required.values())
    status = "PASS" if selfcheck_ok else "UNDECIDABLE"
    reason = None if selfcheck_ok else ("selfcheck_failed:" +
                                        ",".join(k for k, v in required.items() if not v))
    return {
        "case": case.get("case"), "replay_index": case.get("replay_index"),
        "child_kernel": ck, "child_cherry": cid,
        "terminal_state_injected": case.get("terminal_state"),
        "terminal_reason_source": (case.get("terminal") or {}).get("reason"),
        "D_DOM_MO": d_dom_mo, "D_DOM_paint": d_dom_paint, "D_commit": d_commit,
        "t_commit": t_commit, "t_store_post": t_store_post, "t_evt": t_evt,
        "t_ui": t_ui, "t_paint": t_paint,
        "t_first_feedback_visible": {"value": None, "surface": "none",
                                     "null_reason": "no_click_in_replay"},
        "D_total": {"value": None,
                    "null_reason": "replay_has_no_click_or_kernel_abort(t_kernel/t_record null)"},
        "commit_seq": {"value": None,
                       "null_reason": "EUREKA_F02R9B_SEQ not honored in Electron renderer (D-T2)"},
        "t_decide_inject_epoch": confirm.get("decide"),
        "idle_replay": {"injected": False,
                        "null_reason": "p2_registry_not_reachable_from_cdp(module-local singleton)",
                        "recorded_idle_t": (case.get("idle") or {}).get("t")},
        "selfcheck": {"verdict": "PASS" if selfcheck_ok else "UNDECIDABLE",
                      "required": required, "observer_hits": obs_hits,
                      "inject_echo": {k: confirm.get(k) for k in
                                      ("ok", "id", "state", "neg_invalid_state_created_evt",
                                       "valid_state_created_evt", "decide")}},
        "status": status, "reason": reason,
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--replay-index", type=int, required=True)
    ap.add_argument("--replay-json", default=str(REPLAY_JSON))
    ap.add_argument("--dev-log", default=str(DEV_LOG))
    ap.add_argument("--case-deadline-s", type=float, default=105.0)
    ap.add_argument("--out-dir", default=str(CASES))
    ns = ap.parse_args(argv)

    started = time.time()
    payload = read_json(ns.replay_json, {}) or {}
    cases = payload.get("cases") or []
    case = next((c for c in cases if c.get("replay_index") == ns.replay_index), None)
    cdir = pathlib.Path(ns.out_dir) / ("c4_%02d" % ns.replay_index)
    cdir.mkdir(parents=True, exist_ok=True)
    if case is None:
        out = {"case_index": ns.replay_index, "status": "BLOCKED",
               "reason": "replay_case_not_found", "verdict": "BLOCKED"}
        write_json(cdir / "case.json", out)
        print(json.dumps(out, ensure_ascii=False))
        return 2

    before = port_owners()
    inj = {"state": case.get("terminal_state"), "reasonCode": (case.get("terminal") or {}).get("reason"),
           "case": case.get("case")}
    P.CONFIRM = REPLAY_JS.replace("__PAYLOAD__", json.dumps(inj, ensure_ascii=False))
    P.C3_FEEDBACK_ARM = NOOP_C3_ARM

    sub = "c4_c%02d" % ns.replay_index
    sys.argv = [str(HERE / "c4_run_case.py"),
                "--tier", "single", "--samples", "1",
                "--case-deadline-s", str(ns.case_deadline_s),
                "--out-subdir", sub, "--tag", "c4_replay",
                "--instrument", "on", "--terminal-channel", "off",
                "--facts-store", "off", "--skip-terminal-probe", "off",
                "--stable-nodes", "off", "--mirror-wake", "on",
                "--facts-flush-sync", "off", "--p1b-flush-sync", "off",
                "--frame-log", ns.dev_log, "--r155f-seg", "off", "--r155f-prof", "off"]
    rc = 1
    err = None
    try:
        rc = P.main()
    except SystemExit as exc:  # argparse
        rc = int(exc.code or 0)
    except Exception as exc:  # noqa: BLE001
        import traceback
        err = "%s:%s" % (type(exc).__name__, str(exc)[:300])
        traceback.print_exc()
    after = port_owners()
    own = owner_check(before, after)

    timeline = read_json(OUT_ROOT / sub / "timeline.json", {}) or {}
    processed = postprocess(timeline, case)
    processed.update({
        "arm": "C4", "node": "N4e", "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "replay_index": ns.replay_index, "elapsed_s": round(time.time() - started, 1),
        "probe_rc": rc, "probe_error": err,
        "source": {"truth_db": str(P.KDB if hasattr(P, "KDB") else "") , "case": case.get("case"),
                   "terminal": case.get("terminal"), "idle": case.get("idle")},
        "renderer_flags_r13_5b_terminal_channel": payload.get("r13_5b_terminal_channel"),
        "renderer_flags_current": timeline.get("renderer_flags"),
        "limitation": payload.get("limitation"),
        "owner_check": own,
        "ports_before": before, "ports_after": after,
    })
    if not own.get("ok"):
        processed["status"] = "UNDECIDABLE"
        processed["reason"] = "owner_mismatch_or_instance_ports_missing"
        processed["selfcheck"]["verdict"] = "UNDECIDABLE"
    if err:
        processed["status"] = "UNDECIDABLE"
        processed["reason"] = "probe_exception:" + err

    write_json(cdir / "case.json", processed)
    # copy the raw timeline pointer for traceability
    write_json(cdir / "timeline_ref.json",
               {"timeline": str(OUT_ROOT / sub / "timeline.json"),
                "value": timeline.get("value"), "n_samples": len(timeline.get("samples") or [])})

    # cleanup this case's real delegated child (kernel-direct abort; no product write)
    ck = processed.get("child_kernel")
    abort = {"attempted": bool(ck), "child_kernel": ck}
    if ck:
        try:
            r = P.L.http_json("POST", P.L.KERNEL + "/session/%s/abort%s" % (ck, P.L.ROOT_QUERY),
                              payload={}, timeout=15)
            abort.update(ok=True, code=r.get("code"))
        except Exception as exc:  # noqa: BLE001
            abort.update(ok=False, error="%s:%s" % (type(exc).__name__, str(exc)[:160]))
    processed["cleanup_abort_child"] = abort
    write_json(cdir / "case.json", processed)

    summary = {k: processed.get(k) for k in
               ("case", "replay_index", "D_DOM_MO", "D_DOM_paint", "D_commit",
                "t_commit", "child_cherry", "selfcheck", "status", "reason", "elapsed_s")}
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0 if processed.get("status") in ("PASS", "UNDECIDABLE") else 1


if __name__ == "__main__":
    raise SystemExit(main())
