# -*- coding: utf-8 -*-
"""R17-RERUN-3 resource-gate red-first proof (popper:先红后绿, 红归因锚).

RED  : constructed avail < 6144 must BLOCK (threshold preserved; gate is not a no-op).
GREEN: real ~14GB must PASS; a single transient low then recovery must NOT block.
Also: OS avail vs psutil avail vs L.free_mb instrument consistency; stable reader sanity.
E2E  : adapter preflight with --avail-floor-mb 100000000 -> BLOCKED; default floor -> PASS.
"""
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import time

ROOT = pathlib.Path(r"D:\eureka_agent")
ADAPTER = ROOT / "test_reports" / "_harness" / "test_entry_adapter.py"
OUT = ROOT / "test_reports" / "r17_rerun3" / "evidence"
OUT.mkdir(parents=True, exist_ok=True)
NO_WINDOW = 0x08000000

spec = importlib.util.spec_from_file_location("f40_adapter", str(ADAPTER))
A = importlib.util.module_from_spec(spec)
spec.loader.exec_module(A)

sys.path.insert(0, str(ROOT / "test_reports" / "r17" / "_harness"))
import f02deep_common_r17 as L

checks = []
def chk(name, ok, detail):
    checks.append({"name": name, "ok": bool(ok), "detail": detail})

# ---- unit: threshold preserved (RED fires, GREEN passes) --------------------
chk("evaluate_low_blocks", A.evaluate_resources(6000.0, 0.0, 0.0, 1024.0, 6144.0) == "resource_avail_low",
    {"avail": 6000.0, "floor": 6144.0, "got": A.evaluate_resources(6000.0, 0.0, 0.0, 1024.0, 6144.0)})
chk("evaluate_high_passes", A.evaluate_resources(14000.0, 0.0, 0.0, 1024.0, 6144.0) is None,
    {"avail": 14000.0, "floor": 6144.0})

# ---- unit: debounce semantics ---------------------------------------------
import importlib
s1 = 0
g1, s1, c1 = A.confirm_avail_gate(6000.0, 6144.0, s1)
g2, s2, c2 = A.confirm_avail_gate(6000.0, 6144.0, s1)
g3, s3, c3 = A.confirm_avail_gate(6000.0, 6144.0, s2)
chk("debounce_single_low_no_block", (c1 is False and c2 is False),
    {"streaks": [s1, s2], "confirmed": [c1, c2]})
chk("debounce_three_consecutive_blocks", c3 is True,
    {"streak": s3, "confirmed": c3, "confirm_ticks": A.AVAIL_CONFIRM_TICKS})
# transient then recovery resets streak
_, sa, ca = A.confirm_avail_gate(6000.0, 6144.0, 2)
_, sb, cb = A.confirm_avail_gate(14000.0, 6144.0, 2)
chk("debounce_recovery_resets", (ca is True and sb == 0 and cb is False),
    {"after_third_streak": sa, "recovered_streak": sb, "recovered_confirmed": cb})

# ---- instrument consistency (OS vs psutil vs L.free_mb) --------------------
os_av = A._avail_mb_ctypes()
ps_av = A.read_avail_mb()
l_av = float(L.free_mb())
delta_os_ps = abs(float(os_av) - float(ps_av)) if (os_av is not None and ps_av is not None) else None
chk("instrument_os_psutil_consistent", (delta_os_ps is not None and delta_os_ps <= 64.0),
    {"os_avail_mb": os_av, "psutil_avail_mb": ps_av, "delta_mb": delta_os_ps})
chk("instrument_L_free_mb_matches", abs(l_av - float(ps_av)) <= 64.0,
    {"L_free_mb": l_av, "psutil_avail_mb": ps_av})
stable = L.free_mb_stable(5, 0.02)
chk("stable_reader_real_high", isinstance(stable, int) and stable > 6144,
    {"free_mb_stable": stable, "free_mb": L.free_mb()})

# ---- e2e: adapter preflight BLOCK (huge floor) -----------------------------
def run_adapter(tag, extra, timeout_s):
    ev = OUT / ("redfirst_e2e_" + tag)
    cmd = [sys.executable, str(ADAPTER), "--script", sys.executable,
           "--script-arg", "-c", "--script-arg", "import time;time.sleep(2);print('ok')",
           "--evidence-dir", str(ev), "--no-window"] + extra
    t0 = time.time()
    cp = subprocess.run(cmd, capture_output=True, timeout=timeout_s,
                        creationflags=NO_WINDOW, cwd=str(ROOT))
    wall = round(time.time() - t0, 2)
    summary = {}
    try:
        summary = json.loads((ev / "summary.json").read_text(encoding="utf-8"))
    except Exception:
        pass
    case = (summary.get("cases") or [{}])[0]
    return {"rc": cp.returncode, "wall_s": wall,
            "status": case.get("status"), "reason": case.get("reason"),
            "counts": summary.get("counts")}

red = run_adapter("red_floor1e8", ["--avail-floor-mb", "100000000",
                                   "--case-timeout-s", "20", "--whole-timeout-s", "30", "--stall-s", "5"], 45)
chk("e2e_red_constructed_low_BLOCKED", (red["rc"] == 2 and red["status"] == "BLOCKED"
                                        and "resource" in str(red["reason"])), red)
green = run_adapter("green_real_high", ["--case-timeout-s", "20", "--whole-timeout-s", "30", "--stall-s", "5"], 45)
chk("e2e_green_real_high_PASS", (green["rc"] == 0 and green["status"] == "PASS"), green)

ok = all(c["ok"] for c in checks)
out = {"schema": "r17.rerun3.redfirst.avail_gate.v1",
       "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
       "ok": ok, "checks": checks,
       "note": ("RED = constructed avail<6144 blocks (threshold preserved); GREEN = real ~now avail and "
                "single-transient-then-recovery do not block; debounce confirms only 3 consecutive low ticks "
                "(1.5s window at watchdog tick 0.5s). e2e RED uses preflight huge floor (hard-gate path).")}
(OUT / "redfirst_avail_gate.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({"ok": ok, "checks": [{"n": c["name"], "ok": c["ok"]} for c in checks]}, ensure_ascii=False))
