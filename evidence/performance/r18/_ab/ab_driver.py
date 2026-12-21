# -*- coding: utf-8 -*-
"""R18 child-stop A/B control: same env, same case, only the pilot instrument differs.

red   -> stop_pilot_unfixed_r18.py (child branch uses ROOT terminal; old instrument)
green -> stop_pilot_r17.py          (fixed; child branch uses TARGET child terminal)

Both go through the single F40 entry adapter with --mdlt-gate hard + registered manifest,
exactly like the formal runner does.
"""
import json
import os
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
V4 = os.path.join(ROOT, "test_reports", "r17_rerun_v4_20261122", "_harness")
if V4 not in sys.path:
    sys.path.insert(0, V4)
import run_p5_ss_n21_v4 as R  # noqa: E402

ADAPTER = os.path.join(ROOT, "test_reports", "_harness", "test_entry_adapter.py")
FIXED = os.path.join(ROOT, "test_reports", "r17", "_harness", "stop_pilot_r17.py")
UNFIXED = os.path.join(ROOT, "test_reports", "r17", "_harness",
                       "_ab_control_stop_pilot_unfixed.py")
MANIFEST = os.path.join(ROOT, ".opencode", "skills", "mdlt-machinery", "references",
                        "manifests", "r17add_dtotal_child_stop_n21.md")
CREATE_NO_WINDOW = 0x08000000
AB_ROOT = os.path.join(ROOT, "test_reports", "r18", "_ab")


def _readj(p):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return None


def run_case(tag, script, case_id):
    evidence_dir = os.path.join(AB_ROOT, tag, case_id)
    if os.path.isdir(evidence_dir):
        import shutil
        shutil.rmtree(evidence_dir, ignore_errors=True)
    run_dir = os.path.join(evidence_dir, "run")
    # NOTE: do NOT pre-create evidence_dir/run — adapter enforces run-scoped empty dir.
    R.configure_run("R18_FIX_CHILD_AB")
    env = R._case_env()
    cmd = [
        sys.executable, ADAPTER,
        "--script", script,
        "--script-arg", "--arm", "--script-arg", "clean",
        "--script-arg", "--mode", "--script-arg", "child-stop",
        "--script-arg", "--leaf-ping-n", "--script-arg", "25",
        "--script-arg", "--case-id", "--script-arg", case_id,
        "--script-arg", "--out-dir", "--script-arg", run_dir,
        "--case-id", case_id,
        "--evidence-dir", evidence_dir,
        "--mdlt-gate", "hard",
        "--manifest", MANIFEST,
        "--case-timeout-s", "120",
        "--whole-timeout-s", "300",
        "--step-timeout-s", "30",
        "--stall-s", "30",
        "--approved-overrun",
        "--approval-ref", "R18-AB-CONTROL",
    ]
    t0 = time.monotonic()
    proc = subprocess.Popen(cmd, cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            creationflags=CREATE_NO_WINDOW)
    out = b""
    timed_out = False
    try:
        out, _ = proc.communicate(timeout=330)
        rc = proc.returncode
    except subprocess.TimeoutExpired:
        timed_out = True
        proc.kill()
        rc = None
    wall = round(time.monotonic() - t0, 1)
    result = _readj(os.path.join(evidence_dir, case_id, "result.json")) or {}
    sp = _readj(os.path.join(run_dir, "stop_pilot.json")) or {}
    rec = {
        "tag": tag,
        "script": os.path.relpath(script, ROOT),
        "case_id": case_id,
        "evidence_dir": evidence_dir,
        "adapter_rc": rc,
        "timed_out": timed_out,
        "wall_s": wall,
        "adapter_status": result.get("status"),
        "adapter_reason": result.get("reason"),
        "case_verdict": result.get("case_verdict"),
        "pilot_verdict": sp.get("verdict"),
        "pilot_reason": sp.get("reason"),
        "terminal_kernel_scope": sp.get("terminal_kernel_scope"),
        "child_stop_target_kernel": sp.get("child_stop_target_kernel"),
        "D_total": sp.get("D_total"),
        "selfcheck_ok": (sp.get("selfcheck") or {}).get("ok"),
        "terminal_count": (sp.get("terminal") or {}).get("count"),
        "adapter_tail": out.decode("utf-8", "replace")[-800:],
    }
    os.makedirs(os.path.join(AB_ROOT, tag), exist_ok=True)
    with open(os.path.join(AB_ROOT, tag, "abd.json"), "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)
    print(json.dumps(rec, ensure_ascii=True))
    return rec


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "red"
    if which == "red":
        run_case("red", UNFIXED, "r18_ab_child_red_01")
    else:
        run_case("green_smoke%d" % (int(sys.argv[2]) if len(sys.argv) > 2 else 1),
                 FIXED, "r18_ab_child_green_%s" % (sys.argv[2] if len(sys.argv) > 2 else "01"))
