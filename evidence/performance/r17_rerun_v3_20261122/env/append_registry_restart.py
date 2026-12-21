# -*- coding: utf-8 -*-
"""Append-only registry rows for the WP-2 controlled restart (dev-70)."""
from __future__ import annotations

import pathlib

REG = pathlib.Path(r"D:\eureka_agent\test_reports\instances\OFFSET_REGISTRY.md")

ROW_RELEASED = (
    "| 70 (R17-RERUN-V3 controlled restart 2026-11-22) RELEASED | dev isolated instance "
    "(tag=dev-70) + DEDICATED bridge 8781 (pid 38656, guard 33368) + ISOLATED kernel 23342 "
    "(pid 31692) | R17-RERUN-V3 (pre-restart, CDP HTTP unresponsive) | **RELEASED** | "
    "2026-11-22T11:39:41+08:00 | 2026-11-22T12:52:34+08:00 | trigger: CDP 9403 /json/version "
    "0/3 and /json 0/3 (all ~5.0s timeout) while TCP accept still OK, 0 bytes back "
    "(H2_tcp_ok_http_unresponsive, 3/3 rounds) - real-pointer sampling blocked; controlled "
    "stop: start_dev.py --stop --json (rc=0, killed start_dev child 40784 + "
    "dev(owned) 22180; ports 5243/23403/23404 released) then recorded-PID residuals only: "
    "taskkill /PID 33368 /T /F (bridge guard -> bridge 38656) and taskkill /PID 31692 /T /F "
    "(kernel); all six ports 5243/9403/23403/23404/8781/23342 FREE; no name/port kill; shared "
    "23336/8770 absent before+after, HSG 8779(37800) + Cherry 23333(28632) unchanged; dev-77/"
    "dev-59 untouched; kernel/bridge data kept; evidence test_reports/"
    "r17_rerun_v3_20261122/env/{10_restart_before.json,10b_cdp_tcp_before.json,11_stop.json} |\n"
)

ROW_INUSE = (
    "| 70 (R17-RERUN-V3 controlled restart 2026-11-22) | dev isolated instance (tag=dev-70) + "
    "DEDICATED bridge 8781 (pid 26704, guard 39420) + ISOLATED kernel 23342 (pid 33796) | "
    "R17-RERUN-V3 (post-restart, sampling continues) | **IN USE** | 2026-11-22T12:53:41+08:00 | "
    "- | clean restart after all six ports FREE: kernel_launcher_r17.py --arm clean (kernel "
    "33796) -> run_r17.py --arm clean --start-bridge (bridge 26704, guard 39420) -> "
    "launch_dev70_r17.py --arm clean = READY/PASS (start_dev 42808 / dev node 40432 / electron "
    "16548); runtime_ports_dev-70.json vite 5243 / cdp 9403 / api 23403 / bridge 8781 / kernel "
    "23342 (pid 16548); readiness all-required true incl. CDP /json/version 3/3 (2-35ms) and "
    "/json 3/3, kernel ready+offset 70, bridge kernelChannel=up->23342 prokaryon "
    "deepseek:deepseek-flash, session/status 200, CDP owner 16548 = runtime_ports pid, avail "
    "8380MB>=6144; restart cleared the CDP wedge (before 0/3 H2 -> after 3/3 H3) but root cause "
    "remains a candidate, not a conclusion; shared 23336/8770 absent, HSG 8779(37800) + Cherry "
    "23333(28632) unchanged; dev-77/dev-59 untouched; evidence test_reports/"
    "r17_rerun_v3_20261122/env/{11e_start_steps.json,12_ready.json,12_cdp_after.json,13_result.json} |\n"
)


def main():
    before = REG.read_text(encoding="utf-8")
    assert ROW_RELEASED not in before and ROW_INUSE not in before, "rows already appended"
    tail = "" if before.endswith("\n") else "\n"
    with REG.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(tail + ROW_RELEASED + ROW_INUSE)
    after = REG.read_text(encoding="utf-8")
    print("appended", len(after) - len(before), "chars; released_rows=",
          after.count("controlled restart 2026-11-22) RELEASED"),
          "inuse_rows=", after.count("controlled restart 2026-11-22) |"))


if __name__ == "__main__":
    main()
