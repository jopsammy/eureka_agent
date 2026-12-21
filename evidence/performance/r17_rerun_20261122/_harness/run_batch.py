# -*- coding: utf-8 -*-
"""R17-RERUN leaf A · batch driver for the F40 adapter (root-stop D_total sampling).

Thin orchestration only: it sets the frozen env, calls
`test_reports/_harness/test_entry_adapter.py` once per case (serial), and prints the
adapter's per-case summary. It owns no verdict logic: the adapter owns the code-level
walls, resource gate and evidence structure; `timing_decomp_r17.py` owns the oracle.

Usage:
  python run_batch.py --batch b01 --cases A_c01,A_c02 [--leaf-ping 70]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
ADAPTER = os.path.join(ROOT, "test_reports", "_harness", "test_entry_adapter.py")
SCRIPT = os.path.join(ROOT, "test_reports", "r17", "_harness", "timing_decomp_r17.py")
MANIFEST = os.path.join(ROOT, ".opencode", "skills", "mdlt-machinery", "references",
                        "manifests", "r17_dtotal_child_stop.md")
RUN_ROOT = os.path.join(ROOT, "test_reports", "r17_rerun_20261122", "runs", "A")


def case_env():
    env = dict(os.environ)
    env.update({
        "R17_OFFSET": "70",
        "R17_INSTANCE_TAG": "dev-70",
        "R17_TREE_PROMPT": "longwindow",
        "R17_V2": "1",
        "R17_GATE_STABLE_POLLS": "3",
        "R17_SUPPRESS_REFRESH_AFTER_BIG": "1",
        "R17_SP_WALL": "100",
        "F34_KERNEL_BACKEND": "prokaryon",
        "F34_KERNEL_BASE": "http://127.0.0.1:23342",
        "F34_KERNEL_DB": os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                                      "kernel-data-70", "truth_eureka.db"),
        "R155F_AGENTS_DB": os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                                        "userData-70", "Data", "agents.db"),
        "R9_CDP_PORT": "9403",
        "R9_VITE_PORT": "5243",
        "PYTHONIOENCODING": "utf-8",
    })
    return env


def run_case(case_id, leaf_ping, case_timeout, whole_timeout):
    case_dir = os.path.join(RUN_ROOT, case_id)
    out_dir = os.path.join(case_dir, "run")
    ev_dir = os.path.join(case_dir, "f40")
    for d in (case_dir,):
        os.makedirs(d, exist_ok=True)
    argv = [
        sys.executable, ADAPTER,
        "--script", SCRIPT,
        "--script-arg", "--case-id", "--script-arg", case_id,
        "--script-arg", "--out-dir", "--script-arg", out_dir,
        "--script-arg", "--mode", "--script-arg", "root-stop",
        "--script-arg", "--preboot-c2", "--script-arg", "none",
        "--script-arg", "--leaf-ping-n", "--script-arg", str(leaf_ping),
        "--case-id", case_id,
        "--evidence-dir", ev_dir,
        "--cwd", ROOT,
        "--case-timeout-s", str(case_timeout),
        "--whole-timeout-s", str(whole_timeout),
        "--step-timeout-s", "30",
        "--stall-s", "30",
        "--mdlt-gate", "hard",
        "--manifest", MANIFEST,
        "--no-window",
    ]
    t0 = time.time()
    proc = subprocess.run(argv, cwd=ROOT, env=case_env(), timeout=whole_timeout + 90,
                          capture_output=True)
    wall = round(time.time() - t0, 1)
    summary_path = os.path.join(ev_dir, "summary.json")
    summary = None
    try:
        with open(summary_path, "r", encoding="utf-8") as fh:
            summary = json.load(fh)
    except (OSError, ValueError):
        pass
    case_verdict = None
    if isinstance(summary, dict):
        cases = summary.get("cases") or []
        if cases:
            case_verdict = (cases[0] or {}).get("verdict")
    timing_path = os.path.join(out_dir, "timing_decomp.json")
    timing = None
    try:
        with open(timing_path, "r", encoding="utf-8") as fh:
            timing = json.load(fh)
    except (OSError, ValueError):
        pass
    return {
        "case_id": case_id,
        "adapter_rc": proc.returncode,
        "adapter_case_verdict": case_verdict,
        "wall_s": wall,
        "out_dir": out_dir,
        "evidence_dir": ev_dir,
        "timing_path": timing_path if timing else None,
        "case_verdict": (timing or {}).get("verdict"),
        "case_reason": (timing or {}).get("reason"),
        "gate": (timing or {}).get("gate"),
        "t_main_source": (timing or {}).get("t_main_source"),
        "D_total": ((timing or {}).get("metrics") or {}).get("D_total"),
        "identity_ok": (((timing or {}).get("metrics") or {}).get("identity") or {}).get("ok"),
        "adapter_stdout_tail": (proc.stdout or b"").decode("utf-8", "replace")[-1500:],
        "adapter_stderr_tail": (proc.stderr or b"").decode("utf-8", "replace")[-800:],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", required=True, help="comma separated case ids")
    ap.add_argument("--leaf-ping", type=int, default=70)
    ap.add_argument("--case-timeout", type=float, default=118.0)
    ap.add_argument("--whole-timeout", type=float, default=240.0)
    args = ap.parse_args()
    results = []
    for case_id in [c.strip() for c in args.cases.split(",") if c.strip()]:
        res = run_case(case_id, args.leaf_ping, args.case_timeout, args.whole_timeout)
        results.append(res)
        print(json.dumps(res, ensure_ascii=False), flush=True)
        print("=" * 100, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
