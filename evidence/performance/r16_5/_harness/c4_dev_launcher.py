# -*- coding: utf-8 -*-
"""C4 wrapper around the N2 dev-68 launcher (offset 68: vite 5241/cdp 9401/api 23401).

New file. The N2 launcher (launch_dev68_r165.py) is imported but NOT modified; its arm
globals are re-pointed to `arms/C4` before dispatching the start sequence.

Import-time note: the N2 module parses `--arm` at import and hard-exits unless it is
clean|storm. We therefore feed it `clean` at import (so the instrument flag matches the C0
clean baseline: EUREKA_F02R9B_INSTRUMENT=0) and then re-point only the DATA ROOT to arms/C4.
"""
from __future__ import annotations

import pathlib
import sys

# import-time arm parser guard: feed "clean" (import succeeds), then re-point paths below
sys.argv = [sys.argv[0], "--arm", "clean"]

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import launch_dev68_r165 as LD  # noqa: E402

R165 = pathlib.Path(r"D:\eureka_agent") / "test_reports" / "r16_5"
LD.ARMRootOverride = True
LD.ARM_ROOT = R165 / "arms" / "C4"
LD.LOG = LD.ARM_ROOT / "logs" / "dev68_stdout.log"
LD.KERNEL_DATA = str(LD.ARM_ROOT / "kernel-data")
LD.UD_EXPECT = LD.ARM_ROOT / "userData"
# NOTE: LD.ARM stays "clean" on purpose -> EUREKA_F02R9B_INSTRUMENT=0 (C0 clean baseline).
# All data/evidence paths above are arms/C4.

if __name__ == "__main__":
    raise SystemExit(LD.main())
