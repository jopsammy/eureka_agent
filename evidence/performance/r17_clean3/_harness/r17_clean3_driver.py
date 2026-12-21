# -*- coding: utf-8 -*-
"""R17-CLEAN3 serial C2-only driver (same fixed stack) (offset-77, single device window).

Invokes the F40 adapter once per case (adapter stays the ONLY entry).
Same-stack interleaved C0/C2 schedule; per-case wall <=112s (<=120 hard), whole <=285s,
stall <=30s; resource gate 6144MB + driver RSS <1GB before each case; no-window spawn.
Never starts/stops the dev stack. Writes only under test_reports/r17_clean2/**.

Token meanings: c2 = C2 ON (product default; --preboot-c2 none), c0 = C2 OFF (--preboot-c2 off).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
ADAPTER = os.path.join(ROOT, "test_reports", "_harness", "test_entry_adapter.py")
SCRIPT = os.path.join(ROOT, "test_reports", "r17", "_harness", "timing_decomp_r17.py")
BASEDIR = "test_reports/r17_clean3/measure"
NO_WINDOW = 0x08000000

sys.path.insert(0, os.path.join(ROOT, "test_reports", "r17", "_harness"))
try:
    import term_timing_r17 as TT
except Exception:  # noqa: BLE001
    TT = None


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


def _read_case(out_rel):
    try:
        with open(os.path.join(ROOT, out_rel, "timing_decomp.json"), "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _finite(x):
    return isinstance(x, (int, float)) and x == x


def _layout_hash(ids):
    if not isinstance(ids, list) or not ids:
        return None
    h = hashlib.sha1()
    for i in sorted(str(x) for x in ids):
        h.update(i.encode("utf-8", "replace"))
        h.update(b"\x00")
    return h.hexdigest()[:16]


def _classify(rec, tok):
    base = {"token": tok, "verdict": "NONE", "valid": False, "valid_strict": False,
            "reason": "no_case_json", "gate": {}, "t_click": None, "t_main": None,
            "t_main_source": None, "t_ui_root": None, "t_ui_first_nonroot": None,
            "A_main": None, "B_render": None, "D_total": None, "identity": None,
            "D_commit": None, "D_DOM": None, "terminal_count": None, "layout_hash": None,
            "selfcheck": None, "runId": None, "terminalId": None, "wall_s": None,
            "inner_verdict": None, "inner_reason": None, "pending_root_marker": None,
            "kernel_session_count_at_gate": None, "dom_flip": None}
    if not rec:
        return base
    g = rec.get("gate") or {}
    m = rec.get("metrics") or {}
    inner = rec.get("inner") or {}
    sc = inner.get("selfcheck") or {}
    term = rec.get("target_terminal") or {}
    cm = rec.get("commit_mark") or {}
    t_root = rec.get("t_ui_root")
    t_nr = rec.get("t_ui_first_nonroot")
    term_count = term.get("count")
    gate_ok = (g.get("reached") is True and (g.get("node_count") or 0) >= 10
               and (g.get("label_count") or 0) > 1 and g.get("root_busy") is True)
    instr_ok = (sc.get("ok") is True and isinstance(term_count, int) and term_count >= 1
                and _finite(rec.get("t_click")))
    d_total = m.get("D_total")
    op_ok = bool(gate_ok and instr_ok and _finite(d_total) and (_finite(t_root) or _finite(t_nr)))
    strict_ok = bool(gate_ok and instr_ok and _finite(t_root))
    base.update({
        "verdict": rec.get("verdict"), "valid": op_ok, "valid_strict": strict_ok,
        "reason": rec.get("reason"), "gate": g,
        "t_click": rec.get("t_click"), "t_main": rec.get("t_main"),
        "t_main_source": rec.get("t_main_source"),
        "t_ui_root": t_root, "t_ui_first_nonroot": t_nr,
        "A_main": m.get("A_main"), "B_render": m.get("B_render"), "D_total": d_total,
        "identity": m.get("identity"),
        "D_commit": rec.get("D_commit"), "D_DOM": (rec.get("D_DOM") or {}).get("D_DOM"),
        "terminal_count": term_count,
        "layout_hash": _layout_hash(inner.get("ids_at_stop")), "selfcheck": sc,
        "runId": inner.get("runId"), "terminalId": inner.get("terminalId"),
        "wall_s": rec.get("wall_actual_s"), "inner_verdict": rec.get("inner_verdict"),
        "inner_reason": rec.get("inner_reason"),
        "pending_root_marker": rec.get("pending_root_marker"),
        "kernel_session_count_at_gate": rec.get("kernel_session_count_at_gate"),
        "dom_flip": inner.get("dom_flip"),
    })
    if not base["reason"]:
        base["reason"] = rec.get("inner_reason")
    return base


def _append_jsonl(path, payload):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(payload, ensure_ascii=False) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--schedule", required=True)
    ap.add_argument("--prefix", required=True)
    ap.add_argument("--start-index", type=int, default=1)
    ap.add_argument("--mode", default="root-stop")
    ap.add_argument("--leaf-ping-n", type=int, default=2)
    ap.add_argument("--per-case-s", type=int, default=112)
    ap.add_argument("--whole-s", type=float, default=285.0)
    ap.add_argument("--stall-s", type=float, default=30.0)
    ap.add_argument("--stall-breaks", type=int, default=4)
    ap.add_argument("--summary", required=True)
    ap.add_argument("--jsonl", default="test_reports/r17_clean3/measure/samples_clean3.jsonl")
    a = ap.parse_args()

    if a.whole_s > 300:
        print(json.dumps({"error": "whole_s>300 rejected", "whole_s": a.whole_s}), flush=True)
        return 2
    if a.per_case_s + 8 > 120:
        print(json.dumps({"error": "per_case_s>112 rejected", "per_case_s": a.per_case_s}), flush=True)
        return 2
    if a.stall_s > 30:
        print(json.dumps({"error": "stall_s>30 rejected", "stall_s": a.stall_s}), flush=True)
        return 2

    tokens = [t.strip().lower() for t in a.schedule.split(",") if t.strip()]
    t0 = time.monotonic()
    samples = []
    stop_reason = None
    nonvalid_streak = 0
    max_rss = 0.0
    env = dict(os.environ)
    env.setdefault("R17_TREE_PROMPT", "longwindow")
    env.setdefault("R17_TD_WALL_S", "100")

    for i, tok in enumerate(tokens):
        idx = a.start_index + i
        preboot = "off" if tok == "c0" else "none"
        case_id = "%s-%03d-%s" % (a.prefix, idx, tok)
        out_rel = "%s/cases/%s" % (BASEDIR, case_id)
        ev_rel = "%s/cases/f40_%s" % (BASEDIR, case_id)

        elapsed = time.monotonic() - t0
        # Strict batch wall: only start a case if it can still finish before whole_s
        # (prevents the W16 HB-1 overrun where the last case started right at the deadline).
        if elapsed + a.per_case_s > a.whole_s:
            stop_reason = "whole_deadline_strict(%.0fs+%ss>%.0fs) before %s" % (
                elapsed, a.per_case_s, a.whole_s, case_id)
            break
        avail = _avail_mb()
        if avail is not None and avail < 6144:
            stop_reason = "resource_avail_low(%s<6144) before %s" % (avail, case_id)
            break
        r = _rss_mb(os.getpid())
        if r:
            max_rss = max(max_rss, r)
            if r >= 1024:
                stop_reason = "driver_rss_high(%s>=1024)" % round(r, 1)
                break

        argv = [sys.executable, ADAPTER, "--script", SCRIPT,
                "--script-arg", "--case-id", "--script-arg", case_id,
                "--script-arg", "--out-dir", "--script-arg", out_rel,
                "--script-arg", "--mode", "--script-arg", a.mode,
                "--script-arg", "--preboot-c2", "--script-arg", preboot,
                "--script-arg", "--order-index", "--script-arg", str(idx),
                "--script-arg", "--leaf-ping-n", "--script-arg", str(a.leaf_ping_n),
                "--case-timeout-s", str(a.per_case_s), "--whole-timeout-s", "120",
                "--step-timeout-s", "30", "--stall-s", str(int(a.stall_s)),
                "--evidence-dir", ev_rel,
                "--json-out", os.path.join(ev_rel, "summary.json")]
        tc0 = time.monotonic()
        try:
            cp = subprocess.run(argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                timeout=a.per_case_s + 8, creationflags=NO_WINDOW,
                                env=env, cwd=ROOT)
            rc = cp.returncode
        except subprocess.TimeoutExpired:
            rc = "TIMEOUT"
        wall = round(time.monotonic() - tc0, 1)
        cls = _classify(_read_case(out_rel), tok)
        cls.update({"case_id": case_id, "preboot": preboot, "rc": rc,
                    "wall_s_outer": wall, "index": idx,
                    "ts": time.strftime("%Y-%m-%dT%H:%M:%S")})
        samples.append(cls)
        _append_jsonl(os.path.join(ROOT, a.jsonl), cls)
        print(json.dumps({"i": idx, "case": case_id, "token": tok, "verdict": cls["verdict"],
                          "valid": cls["valid"], "valid_strict": cls["valid_strict"],
                          "gate": (cls.get("gate") or {}).get("node_count"),
                          "label": (cls.get("gate") or {}).get("label_count"),
                          "root_busy": (cls.get("gate") or {}).get("root_busy"),
                          "A_main": cls["A_main"], "B_render": cls["B_render"],
                          "D_total": cls["D_total"], "root_ui": _finite(cls["t_ui_root"]),
                          "reason": cls["reason"], "wall": wall}, ensure_ascii=True), flush=True)

        if cls["valid"]:
            nonvalid_streak = 0
        else:
            nonvalid_streak += 1
            if nonvalid_streak >= a.stall_breaks:
                stop_reason = "stall_%d_consecutive_nonvalid" % nonvalid_streak
                break

    def _stats(rows):
        xs = sorted(round(float(r["D_total"]), 1) for r in rows if _finite(r.get("D_total")))
        if not xs:
            return {"n": 0}
        def pct(p):
            k = (len(xs) - 1) * p
            lo = int(k)
            hi = min(lo + 1, len(xs) - 1)
            return round(xs[lo] + (xs[hi] - xs[lo]) * (k - lo), 1)
        return {"n": len(xs), "min": xs[0], "p50": pct(0.5), "p95": pct(0.95),
                "max": xs[-1], "mean": round(sum(xs) / len(xs), 1)}

    by_arm = {}
    for s in samples:
        b = by_arm.setdefault(s["token"], {"attempted": 0, "valid": 0, "valid_strict": 0})
        b["attempted"] += 1
        b["valid"] += 1 if s["valid"] else 0
        b["valid_strict"] += 1 if s["valid_strict"] else 0

    valids = [s for s in samples if s["valid"]]
    out = {"schema": "r17.clean2.batch.v1", "prefix": a.prefix, "mode": a.mode,
           "schedule": tokens, "start_index": a.start_index,
           "attempted": len(samples), "valid": len(valids), "by_arm": by_arm,
           "stop_reason": stop_reason, "max_driver_rss_mb": round(max_rss, 1),
           "wall_total_s": round(time.monotonic() - t0, 1),
           "D_total_stats_all": _stats(samples),
           "D_total_stats_c2": _stats([s for s in samples if s["token"] == "c2"]),
           "D_total_stats_c0": _stats([s for s in samples if s["token"] == "c0"]),
           "samples": samples}
    os.makedirs(os.path.dirname(os.path.join(ROOT, a.summary)) or ".", exist_ok=True)
    with open(os.path.join(ROOT, a.summary), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"summary": a.summary, "attempted": len(samples), "valid": len(valids),
                      "by_arm": by_arm, "stop_reason": stop_reason,
                      "wall_total_s": out["wall_total_s"],
                      "stats_c2": out["D_total_stats_c2"],
                      "stats_c0": out["D_total_stats_c0"]}, ensure_ascii=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

