#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Thin driver: reuse iso_probe.py UNCHANGED, only correct its stale provider
constants to the values the live stack (start_dev.py) actually uses:
  - PROVIDER      : "Cherry-deepseek" -> "deepseek"   (contract now exposes 'deepseek')
  - MODEL_REF     : "Cherry-deepseek/deepseek-v4-flash" -> "deepseek/deepseek-v4-flash"
  - MODEL         : "deepseek-flash" (unchanged; required model ID)
  - KERNEL_DEFAULT: "deepseek:deepseek-flash" (unchanged)
Passes through argv to iso_probe.main(), so all run logic/cleanup/deadline are the tool's.
"""
import os
import sys

ROOT = r"D:\eureka_agent"
ISO_DIR = os.path.join(ROOT, "test_reports", "perf_resp_20261130", "iso")
sys.path.insert(0, ISO_DIR)

import iso_probe  # noqa: E402

iso_probe.PROVIDER = "deepseek"
iso_probe.MODEL_REF = "deepseek/deepseek-v4-flash"
iso_probe.MODEL = "deepseek-flash"
iso_probe.KERNEL_DEFAULT_MODEL = "deepseek:deepseek-flash"

if __name__ == "__main__":
    sys.argv = ["iso_probe.py"] + sys.argv[1:]
    raise SystemExit(iso_probe.main())
