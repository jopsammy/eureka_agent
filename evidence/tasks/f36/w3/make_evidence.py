# -*- coding: utf-8 -*-
"""Generate f36 W3 static red-first scans and source diffs (evidence only)."""
import difflib
import os
import re

ROOT = r"D:\eureka_agent"
W3 = os.path.join(ROOT, "test_reports", "f36", "w3")
TS_CUR = os.path.join(ROOT, "cherry-studio-v1.9", "src", "main", "services", "OpenCodeKernelManager.ts")
TS_OLD = os.path.join(W3, "pre_change_OpenCodeKernelManager.ts")
SD_CUR = os.path.join(ROOT, "start_dev.py")
SD_OLD = os.path.join(W3, "pre_change_start_dev.py")

tc = open(TS_CUR, encoding="utf-8").read()
to = open(TS_OLD, encoding="utf-8").read()
sc = open(SD_CUR, encoding="utf-8").read()
so = open(SD_OLD, encoding="utf-8").read()

pat = re.compile(
    r"logger\.info\('opencode serve not running, starting it'\)\s*\n\s*await this\.spawnKernel\(\)")
needle = "env['EUREKA_KERNEL_CONFIG_PATH'] = os.path.join(base_dir, 'opencode.json')"
pop_needle = "env.pop('EUREKA_KERNEL_CONFIG_PATH', None)"

lines = [
    "# f36 W3 static scan (red-first two-run)",
    "",
    f"ts_old_baseline_spawn_hits={len(pat.findall(to))}",
    f"ts_current_baseline_spawn_hits={len(pat.findall(tc))}",
    f"ts_old_isSharedOffsetInstance_hits={to.count('isSharedOffsetInstance')}",
    f"ts_current_isSharedOffsetInstance_hits={tc.count('isSharedOffsetInstance')}",
    f"ts_current_ensureAttachedSharedKernel_hits={tc.count('ensureAttachedSharedKernel')}",
    f"start_dev_old_per_instance_config_hits={so.count(needle)}",
    f"start_dev_current_per_instance_config_hits={sc.count(needle)}",
    f"start_dev_current_pop_config_on_non_si={sc.count(pop_needle)}",
    f"start_dev_range_scan_hits={len(re.findall(r'range\(\s*base\s*,\s*base\s*\+\s*scan_limit', sc, re.I))}",
    f"start_dev_scan_limit_hits={sc.lower().count('scan_limit')}",
    f"start_dev_base_fallback_hits={sc.lower().count('base_fallback')}",
    f"start_dev_source_scan_hits={sc.lower().count('source=scan')}",
]
open(os.path.join(W3, "static_scan_w3.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

d1 = difflib.unified_diff(
    to.splitlines(True), tc.splitlines(True),
    fromfile="pre_change/OpenCodeKernelManager.ts", tofile="current/OpenCodeKernelManager.ts")
open(os.path.join(W3, "diff_OpenCodeKernelManager.patch"), "w", encoding="utf-8").write("".join(d1))

d2 = difflib.unified_diff(
    so.splitlines(True), sc.splitlines(True),
    fromfile="pre_change/start_dev.py", tofile="current/start_dev.py")
open(os.path.join(W3, "diff_start_dev.patch"), "w", encoding="utf-8").write("".join(d2))

print("\n".join(lines))
