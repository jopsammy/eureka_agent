# -*- coding: utf-8 -*-
"""R17-HISTORICAL-21 serial child-stop round driver (one fixed stack, offset-77).

Calls the formal MDLT runner (which wraps the F40 adapter = the only entry) once per ROUND
with up to 4 sequential cases (case<=112s, whole<=290s). No stack start/stop, no product
writes; evidence is run-scoped under test_reports/r17_historical21/**.

valid (per case) = gate(reached, node>=4, root_busy) AND flow four steps live
                   (select click ok / terminate click ok / modal open / confirm ok)
                   AND target session.terminal count==1
                   AND t_decide + t_ui finite AND identity |D_total-(A_main+B_render)|<=2ms
Invalid samples are excluded from the denominator; no case id is reused.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
RUNNER = os.path.join(ROOT, ".opencode", "skills", "mdlt-machinery", "scripts", "mdlt_runner.py")
SCRIPT = os.path.join(ROOT, "test_reports", "r17", "_harness", "timing_decomp_r17.py")
BASE = "test_reports/r17_historical21"
NO_WINDOW = 0x08000000

ENV = {
    "R17_OFFSET": "77",
    "R17_INSTANCE_TAG": "dev-77",
    "R17_V2": "1",
    "R17_TREE_PROMPT": "longwindow",
    "R17_KERNEL_PORT": "23349",
    "F34_KERNEL_BASE": "http://127.0.0.1:23349",
    "F34_KERNEL_BACKEND": "prokaryon",
    "F34_KERNEL_DB": os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                                  "kernel-data-77", "truth_eureka.db"),
    "R155F_AGENTS_DB": os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                                    "userData-77", "Data", "agents.db"),
    "R17_CDP_PORT": "9410",
    "R17_VITE_PORT": "5250",
    "R17_API_PORT": "23410",
    "R17_BRIDGE_PORT": "8788",
    "R17_TD_WALL_S": "100",
    "R17_SP_WALL": "100",
}


def _avail_mb():
    try:
        import ctypes

        class MS(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
        m = MS()
        m.dwLength = ctypes.sizeof(MS)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return int(m.ullAvailPhys // (1024 * 1024))
    except Exception:  # noqa: BLE001
        return None


def _rss_mb(pid):
    try:
        import psutil

        return psutil.Process(pid).memory_info().rss / (1024 * 1024)
    except Exception:  # noqa: BLE001
        return None


def _finite(x):
    return isinstance(x, (int, float)) and x == x


def _classify(rec, case_id):
    out = {"case_id": case_id, "verdict": None, "valid": False, "reason": None,
           "flow": {"select": None, "terminate": None, "modal": None, "confirm": None},
           "gate": {}, "D_total": None, "A_main": None, "B_render": None,
           "D_commit": None, "D_DOM": None, "t_click": None, "t_ui": None,
           "identity": None, "target_terminal_count": None,
           "kernel_session_count": None, "lease_ttl_gt_30s": None,
           "wall_s": None, "tree": {}}
    if not rec:
        out["reason"] = "no_case_json"
        return out
    inner = rec.get("inner") or {}
    g = rec.get("gate") or {}
    m = rec.get("metrics") or {}
    term = rec.get("target_terminal") or {}
    out.update({
        "verdict": rec.get("verdict"), "reason": rec.get("reason") or rec.get("inner_reason"),
        "gate": g, "D_total": m.get("D_total"), "A_main": m.get("A_main"),
        "B_render": m.get("B_render"), "D_commit": rec.get("D_commit"),
        "D_DOM": (rec.get("D_DOM") or {}).get("D_DOM"),
        "t_click": rec.get("t_click"), "t_ui": rec.get("t_ui"),
        "identity": m.get("identity"), "target_terminal_count": term.get("count"),
        "kernel_session_count": rec.get("kernel_session_count_at_gate"),
        "lease_ttl_gt_30s": (rec.get("leases_at_gate") or {}).get("ttl_gt_30000"),
        "wall_s": rec.get("wall_actual_s"),
        "tree": {"node": g.get("node_count"), "label": g.get("label_count"),
                 "root_busy": g.get("root_busy"), "busy_n": g.get("busy_n")},
    })
    out["flow"] = {
        "select": bool((inner.get("child_select_click") or {}).get("ok")),
        "terminate": bool((inner.get("action") or {}).get("ok")),
        "modal": bool((inner.get("terminate_modal") or {}).get("open")),
        "confirm": bool((inner.get("confirm") or {}).get("ok")),
    }
    flow_ok = all(out["flow"].values())
    gate_ok = bool(g.get("reached") and (g.get("node_count") or 0) >= 4 and g.get("root_busy"))
    ident_ok = bool((m.get("identity") or {}).get("ok"))
    out["valid"] = bool(gate_ok and flow_ok and term.get("count") == 1 and ident_ok
                        and _finite(out["D_total"]) and _finite(out["t_click"])
                        and _finite(out["t_ui"]))
    return out


def _read(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _stats(vals):
    xs = sorted(round(float(v), 1) for v in vals if _finite(v))
    if not xs:
        return {"n": 0}

    def pct(p):
        k = (len(xs) - 1) * p
        lo = int(k)
        hi = min(lo + 1, len(xs) - 1)
        return round(xs[lo] + (xs[hi] - xs[lo]) * (k - lo), 1)

    return {"n": len(xs), "min": xs[0], "p50": pct(0.5), "p95": pct(0.95),
            "max": xs[-1], "mean": round(sum(xs) / len(xs), 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", type=int, default=21)
    ap.add_argument("--prefix", required=True)
    ap.add_argument("--start-index", type=int, default=1)
    ap.add_argument("--per-round", type=int, default=3)
    ap.add_argument("--max-attempts", type=int, default=9)
    ap.add_argument("--resume", action="store_true",
                    help="count valid rows already present in --jsonl toward --target")
    ap.add_argument("--round-wall-s", type=float, default=290.0)
    ap.add_argument("--summary", required=True)
    ap.add_argument("--jsonl", default=os.path.join(BASE, "samples.jsonl"))
    a = ap.parse_args()

    env = dict(os.environ)
    env.update(ENV)
    t0 = time.monotonic()
    run_tag = time.strftime("%Y%m%dT%H%M%S")
    samples = []
    pre_valid = 0
    if a.resume:
        try:
            with open(os.path.join(ROOT, a.jsonl), "r", encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        row = json.loads(line)
                    except ValueError:
                        continue
                    if row.get("valid") is True:
                        pre_valid += 1
        except OSError:
            pre_valid = 0
    print(json.dumps({"resume": a.resume, "pre_valid": pre_valid, "target": a.target}),
          flush=True)
    idx = a.start_index
    stop_reason = None
    round_no = 0

    def _local_valid():
        return len([s for s in samples if s["valid"]])

    while pre_valid + _local_valid() < a.target and len(samples) < a.max_attempts:
        round_no += 1
        batch = []
        for _ in range(a.per_round):
            if len(samples) + len(batch) >= a.max_attempts:
                break
            batch.append(idx)
            idx += 1

        avail = _avail_mb()
        if avail is not None and avail < 6144:
            stop_reason = "resource_avail_low(%s<6144)" % avail
            break
        rss = _rss_mb(os.getpid())
        if rss and rss >= 1024:
            stop_reason = "driver_rss_high(%s)" % round(rss, 1)
            break

        argv = [sys.executable, RUNNER, "--recipe", "r17_dtotal_child_stop",
                "--case-timeout-s", "112", "--whole-timeout-s", str(int(a.round_wall_s)),
                "--approved-overrun",
                "--approval-ref", "R17-HISTORICAL-21 human dispatch 2026-11-21 (round<=300s)"]
        for i in batch:
            case_id = "%s-%03d" % (a.prefix, i)
            argv += ["--script", SCRIPT,
                     "--script-arg=--case-id", "--script-arg=" + case_id,
                     "--script-arg=--out-dir", "--script-arg=%s/cases/%s" % (BASE, case_id),
                     "--script-arg=--mode", "--script-arg=child-stop",
                     "--script-arg=--preboot-c2", "--script-arg=none",
                     "--script-arg=--order-index", "--script-arg=%d" % i,
                     "--script-arg=--leaf-ping-n", "--script-arg=2",
                     "--case-id", case_id]
        argv += ["--evidence-dir", "%s/rounds/%s_r%03d" % (BASE, run_tag, round_no),
                 "--json-out", "%s/rounds/%s_r%03d/summary.json" % (BASE, run_tag, round_no)]

        tc0 = time.monotonic()
        try:
            cp = subprocess.run(argv, cwd=ROOT, env=env, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, timeout=a.round_wall_s + 20,
                                creationflags=NO_WINDOW)
            rc = cp.returncode
        except subprocess.TimeoutExpired:
            rc = "TIMEOUT"
        wall = round(time.monotonic() - tc0, 1)

        rows = []
        for i in batch:
            case_id = "%s-%03d" % (a.prefix, i)
            rec = _read(os.path.join(ROOT, BASE, "cases", case_id, "timing_decomp.json"))
            cls = _classify(rec, case_id)
            cls.update({"round": round_no, "rc": rc, "wall_round_s": wall,
                        "ts": time.strftime("%Y-%m-%dT%H:%M:%S")})
            rows.append(cls)
            samples.append(cls)
            with open(os.path.join(ROOT, a.jsonl), "a", encoding="utf-8") as fh:
                fh.write(json.dumps(cls, ensure_ascii=False) + "\n")
            print(json.dumps({"case": case_id, "valid": cls["valid"], "verdict": cls["verdict"],
                              "flow": cls["flow"], "tree": cls["tree"],
                              "D_total": cls["D_total"], "reason": cls["reason"],
                              "wall": cls["wall_s"]}, ensure_ascii=True), flush=True)
        if rc == "TIMEOUT":
            stop_reason = "round_wall_timeout(r%03d)" % round_no
            break

    valids = [s for s in samples if s["valid"]]
    out = {
        "schema": "r17.historical21.child_stop.batch.v1",
        "target": a.target, "attempted": len(samples), "valid": len(valids),
        "pre_valid": pre_valid, "total_valid": pre_valid + len(valids),
        "invalid": len(samples) - len(valids), "stop_reason": stop_reason,
        "rounds": round_no, "wall_total_s": round(time.monotonic() - t0, 1),
        "D_total_stats": _stats([s["D_total"] for s in valids]),
        "A_main_stats": _stats([s["A_main"] for s in valids]),
        "B_render_stats": _stats([s["B_render"] for s in valids]),
        "D_commit_stats": _stats([s["D_commit"] for s in valids]),
        "D_DOM_stats": _stats([s["D_DOM"] for s in valids]),
        "flow_all_four_in_valid": all(all(s["flow"].values()) for s in valids) if valids else None,
        "lease_window_observed_gt_30s": sorted({s["lease_ttl_gt_30s"] for s in valids
                                                if s["lease_ttl_gt_30s"] is not None}),
        "samples": samples,
    }
    with open(os.path.join(ROOT, a.summary), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"summary": a.summary, "attempted": out["attempted"], "valid": out["valid"],
                      "stop_reason": stop_reason, "D_total": out["D_total_stats"]},
                     ensure_ascii=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
