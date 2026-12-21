# -*- coding: utf-8 -*-
"""Append-only registry rows for WP-2 (old dev-70 RELEASED + R17-RERUN-V3 IN USE)."""
from __future__ import annotations

import pathlib

REG = pathlib.Path(r"D:\eureka_agent\test_reports\instances\OFFSET_REGISTRY.md")

ROW_RELEASED = (
    "| 70 (R17-RERUN 2026-11-22) RELEASED | dev isolated instance (tag=dev-70) + "
    "DEDICATED bridge 8781 + ISOLATED kernel 23342 | R17-RERUN (old attempt, INVALID data) | "
    "**RELEASED** | 2026-11-22T11:04:00+08:00 | 2026-11-22T11:37:00+08:00 | exact "
    "start_dev.py --stop --json (EUREKA_SPECTRUM_OFFSET=70 / tag dev-70): killed start_dev "
    "child 32648 + dev(owned) 10712; instance ports 5243/23403/23404 released; then exact-PID "
    "residuals taskkill /PID 26660 /T /F (bridge 8781 guard -> 38800 -> child 23252) and "
    "taskkill /PID 8564 /T /F (kernel 23342 -> children 14008/30996 -> 23284); NO name/port "
    "kill; 5243/9403/23403/23404/8781/23342 all FREE; shared 23336/8770 absent before+after, "
    "HSG 8779(37800) + human Cherry 23333(28632) unchanged; dev-77 (8788/23349/9410/5250) and "
    "dev-59 untouched; evidence test_reports/r17_rerun_v3_20261122/env/{00_before.json,"
    "01_stop_dev.json,02_stop_residual.json,03_prelaunch_ports.json} |\n"
)

ROW_INUSE = (
    "| 70 (R17-RERUN-V3 real-pointer rerun 2026-11-22) | dev isolated instance (tag=dev-70) + "
    "DEDICATED bridge 8781 + ISOLATED kernel 23342 | R17-RERUN-V3 (WP-3/WP-4 real-pointer "
    "sampling) | **IN USE** | 2026-11-22T11:39:41+08:00 | - | clean restart from offset 70 only "
    "after all six ports FREE; launcher preflight requires kernel+bridge healthy, so brought up "
    "with recorded harness launchers (no source change): kernel_launcher_r17.py --arm clean "
    "(kernel 31692) -> run_r17.py --arm clean --start-bridge (bridge 38656, guard 33368) -> "
    "launch_dev70_r17.py --arm clean = READY/PASS (start_dev 40784 / dev node 22180 / electron "
    "2212); runtime_ports_dev-70.json ports vite 5243 / cdp 9403 / api 23403 / bridge 8781 / "
    "kernel 23342 (pid 2212); readiness 14/14 required true (kernel ready + instance.offset=70, "
    "bridge kernelChannel=up -> 23342 prokaryon deepseek:deepseek-flash, session/status 200, "
    "CDP 9403 owner = 2212 = runtime_ports pid, avail>=6144MB); shared 23336/8770 absent, HSG "
    "8779(37800) + Cherry 23333(28632) unchanged; dev-77/dev-59 untouched; reuse 8779 not "
    "hijacked (own HSG unavailable/foreign_bridge); evidence test_reports/"
    "r17_rerun_v3_20261122/** (env/00..04, result.json) |\n"
)


def main():
    before = REG.read_text(encoding="utf-8")
    assert ROW_RELEASED not in before and ROW_INUSE not in before, "rows already appended"
    tail = "" if before.endswith("\n") else "\n"
    with REG.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(tail + ROW_RELEASED + ROW_INUSE)
    after = REG.read_text(encoding="utf-8")
    print("appended", len(after) - len(before), "chars; rows:",
          after.count("70 (R17-RERUN 2026-11-22) RELEASED"),
          after.count("70 (R17-RERUN-V3 real-pointer rerun 2026-11-22)"))


if __name__ == "__main__":
    main()
