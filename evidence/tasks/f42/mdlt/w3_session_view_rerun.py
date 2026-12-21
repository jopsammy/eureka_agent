# -*- coding: utf-8 -*-
"""Bounded re-run of a few W3 cases through the adapter, honouring the resource gate.

Used after the main bounded-batch run when (a) the system avail momentarily
dipped below the 6144MB floor mid-suite, or (b) a live case flaked. Each case
runs in its own adapter invocation; we retry only on a resource gate / missing
result, bounded (<=6 attempts, <=20s wait/inter-attempt). No unbounded loop.
"""
import ctypes
import json
import subprocess
import sys
import time
from pathlib import Path

import os as _os
_F42 = Path(__file__).resolve().parents[1]
if str(_F42) not in sys.path:
    sys.path.insert(0, str(_F42))
from _harness.deadline import run_with_wall  # noqa: E402

_T0 = time.time()
WALL_S = float(_os.environ.get("F42_WALL_S", "2400"))

ROOT = Path(r"D:\eureka_agent")
MDLT = ROOT / "test_reports/f42/mdlt"
ADAPTER = ROOT / "test_reports/_harness/test_entry_adapter.py"
RUNNER = MDLT / "harness/runner.py"
RECIPES = MDLT / "recipes"
MANIFEST = ROOT / ".opencode/skills/mdlt-machinery/references/manifests/f42_tui_session_view.md"
TS = time.strftime("%Y%m%d_%H%M%S")
EV = MDLT / "runs" / ("w3_session_view_rerun_" + TS) / "session_view"
FLOOR = 6144


class MEMSTAT(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


def avail_mb():
    m = MEMSTAT()
    m.dwLength = ctypes.sizeof(MEMSTAT)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ullAvailPhys // (1024 * 1024)


CASES = [
    ("session_view_w3_p1.yaml", "sv.p1.reasoning_prefix"),
    ("session_view_w3_p1.yaml", "sv.p1.bash_block"),
    ("session_view_w3_p1.yaml", "sv.p1.generic_multiline"),
    ("session_view_w3_p1.yaml", "sv.p1.jump_first_last"),
    ("session_view.yaml", "sv.stream_round"),
]


def run_one(fname, cid):
    ev = EV / cid
    ev.mkdir(parents=True, exist_ok=True)
    argv = [sys.executable, str(ADAPTER),
            "--script", sys.executable,
            "--script-arg", str(RUNNER),
            "--script-arg", "--cases", "--script-arg", str(RECIPES / fname),
            "--script-arg", "--case-id", "--script-arg", cid,
            "--script-arg", "--out", "--script-arg", str(ev / cid),
            "--script-arg", "--deadline-s", "--script-arg", "60",
            "--case-id", cid,
            "--evidence-dir", str(ev), "--mdlt-gate", "hard",
            "--manifest", str(MANIFEST),
            "--case-timeout-s", "90", "--whole-timeout-s", "140",
            "--approved-overrun", "--approval-ref", "f42_w3_session_view_20261126",
            "--parallel", "1", "--no-window"]
    t0 = time.time()
    p = subprocess.run(argv, cwd=str(ROOT), capture_output=True, text=True,
                       timeout=160, encoding="utf-8", errors="replace")
    rp = ev / cid / "harness_result.json"
    verdict = None
    passed = total = None
    reason = None
    if rp.is_file():
        d = json.loads(rp.read_text(encoding="utf-8"))
        verdict = d.get("verdict")
        passed = d.get("assertions_passed")
        total = d.get("assertions_total")
        reason = d.get("reason")
    return {"rc": p.returncode, "verdict": verdict, "passed": passed,
            "total": total, "reason": reason, "elapsed_s": round(time.time() - t0, 1),
            "tail": (p.stdout or "")[-300:]}


def main():
    EV.mkdir(parents=True, exist_ok=True)
    out = []
    for fname, cid in CASES:
        res = None
        for attempt in range(6):
            a = avail_mb()
            waited = 0
            while a < FLOOR + 300 and waited < 20:
                time.sleep(5)
                waited += 5
                a = avail_mb()
            if a < FLOOR:
                time.sleep(5)
                continue
            print("case %s attempt %d avail=%dMB" % (cid, attempt + 1, a), flush=True)
            r = run_one(fname, cid)
            r.update({"id": cid, "file": fname, "avail_mb": a, "attempt": attempt + 1})
            res = r
            if r["verdict"] in ("PASS", "FAIL"):
                break
            time.sleep(3)
        out.append(res if res else {"id": cid, "file": fname, "verdict": "BLOCKED",
                                    "reason": "resource_avail_low_all_attempts"})
        print(" -> %s %s" % (cid, out[-1].get("verdict")), flush=True)
    (MDLT / "WAVES").mkdir(parents=True, exist_ok=True)
    p = MDLT / "WAVES" / "W3_session_view_rerun.json"
    p.write_text(json.dumps({"run": TS, "evidence_dir": str(EV), "results": out,
                             "deadline_s": WALL_S, "iterations": len(out),
                             "wall_ms": round((time.time() - _T0) * 1000, 1)},
                            ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"results": {r["id"]: r.get("verdict") for r in out}}, ensure_ascii=False))
    print("evidence", EV)


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        run_with_wall(lambda: time.sleep(0.05), WALL_S, label="self-test")
        print(json.dumps({"self_test": "PASS", "deadline_s": WALL_S,
                          "iterations": 0,
                          "wall_ms": round((time.time() - _T0) * 1000, 1)},
                         ensure_ascii=False))
        raise SystemExit(0)
    run_with_wall(main, WALL_S, label="w3_session_view_rerun")
