# -*- coding: utf-8 -*-
"""Copy r16_6/_harness -> r17/_harness with port/tag rename. Source is never modified."""
from __future__ import annotations

import pathlib
import shutil

ROOT = pathlib.Path(r"D:\eureka_agent")
SRC = ROOT / "test_reports" / "r16_6" / "_harness"
DST = ROOT / "test_reports" / "r17" / "_harness"

FILE_RENAMES = {
    "run_r166.py": "run_r17.py",
    "probe_r166.py": "probe_r17.py",
    "c3_metrics_r166.py": "c3_metrics_r17.py",
    "r166_analysis.py": "r17_analysis.py",
    "redfirst_r166.py": "redfirst_r17.py",
    "selftest_r166.py": "selftest_r17.py",
    "f02deep_common_r166.py": "f02deep_common_r17.py",
    "kernel_launcher_r166.py": "kernel_launcher_r17.py",
    "launch_dev69_r166.py": "launch_dev70_r17.py",
    "provision_arm_r166.py": "provision_arm_r17.py",
    "trace_sidecar_r166.py": "trace_sidecar_r17.py",
    "shared_infra_r166.py": "shared_infra_r17.py",
}

# longest / most specific first
REPLACEMENTS = [
    ("c3_metrics_r166", "c3_metrics_r17"),
    ("r166_analysis", "r17_analysis"),
    ("redfirst_r166", "redfirst_r17"),
    ("selftest_r166", "selftest_r17"),
    ("f02deep_common_r166", "f02deep_common_r17"),
    ("kernel_launcher_r166", "kernel_launcher_r17"),
    ("launch_dev69_r166", "launch_dev70_r17"),
    ("provision_arm_r166", "provision_arm_r17"),
    ("trace_sidecar_r166", "trace_sidecar_r17"),
    ("shared_infra_r166", "shared_infra_r17"),
    ("run_r166", "run_r17"),
    ("probe_r166", "probe_r17"),
    ("R166", "R17"),
    ("r166", "r17"),
    ("R16_6", "R17"),
    ("R16.6", "R17"),
    ("r16_6", "r17"),
    ("dev-69", "dev-70"),
    ("dev69", "dev70"),
    ("dev_69", "dev_70"),
    ("OFFSET = 69", "OFFSET = 70"),
    ('OFFSET = "69"', 'OFFSET = "70"'),
    ("offset 69", "offset 70"),
    ("offset=69", "offset=70"),
    ("offset: 69", "offset: 70"),
    ("23402", "\x00API\x00"),
    ("23403", "\x00APIP1\x00"),
    ("5242", "\x00VITE\x00"),
    ("9402", "\x00CDP\x00"),
    ("8780", "\x00BRIDGE\x00"),
    ("23341", "\x00KERNEL\x00"),
    ("\x00VITE\x00", "5243"),
    ("\x00CDP\x00", "9403"),
    ("\x00API\x00", "23403"),
    ("\x00APIP1\x00", "23404"),
    ("\x00BRIDGE\x00", "8781"),
    ("\x00KERNEL\x00", "23342"),
]


def main() -> int:
    DST.mkdir(parents=True, exist_ok=True)
    copied = []
    for src in sorted(SRC.iterdir()):
        if src.is_dir():
            continue
        if src.suffix.lower() not in (".py", ".md", ".json"):
            continue
        dst = DST / FILE_RENAMES.get(src.name, src.name)
        text = src.read_text(encoding="utf-8-sig")
        for a, b in REPLACEMENTS:
            text = text.replace(a, b)
        dst.write_text(text, encoding="utf-8")
        copied.append((src.name, dst.name, len(text)))
    for a, b, n in copied:
        print("COPY %-32s -> %-32s %d bytes" % (a, b, n))
    print("TOTAL", len(copied))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
