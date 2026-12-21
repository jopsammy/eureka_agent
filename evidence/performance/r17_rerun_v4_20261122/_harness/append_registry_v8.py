# -*- coding: utf-8 -*-
"""Append ONE release row for this leaf to OFFSET_REGISTRY.md (append-only)."""
import io

PATH = r"D:\eureka_agent\test_reports\instances\OFFSET_REGISTRY.md"
ROW = (
    "| 70 (R17-RERUN-V4 leaf UD-SAMPLE fresh-userData re-run 2026-11-22) RELEASED "
    "| dev isolated instance (tag=dev-70) + DEDICATED bridge 8781 + ISOLATED kernel 23342 "
    "| R17-RERUN-V4 / UD-SAMPLE | **RELEASED** | 2026-11-22T23:44:19+08:00 "
    "| 2026-11-23T00:22:00+08:00 "
    "| FRESH userData: old userData-70(263704f/3742.2MB)+kernel-data-70(8f/44.4MB) MOVED to "
    "*.archived-20261122T234419 (NOT deleted); provision clean PROVISIONED sessions 199->0; "
    "boot kernel_launcher->run_r17 --start-bridge->launch_dev70 READY (provider present); "
    "3-min CDP observe 0 fail / 0 kernel respawn; P0_SMOKE_V8 3 (pointer-land 2/3) + "
    "R17_F1_SMOKE8 8 (completed bucket natural_completion=2 [S1-05 recorded + S2-01 lagged]; "
    "interrupted flip 5/5, invalid(dom_flip_missing)=0); E gate valid 5/8<6 -> n21 NOT run "
    "(per brief); exact own start_dev PID-tree kill (root 424) -> six ports "
    "5243/9403/23403/23404/8781/23342 FREE; shared 23336/8770/23333/4096 unchanged, "
    "dev-77/dev-59 untouched; residue=[]; evidence "
    "test_reports/r17_rerun_v4_20261122/{_harness/*,runs/_BOOT_V8,runs/P0_SMOKE_V8,"
    "runs/R17_F1_SMOKE8,runs/_CLEANUP_V8} |\n"
)
with io.open(PATH, "a", encoding="utf-8") as fh:
    fh.write(ROW)
print("appended", len(ROW), "chars")
