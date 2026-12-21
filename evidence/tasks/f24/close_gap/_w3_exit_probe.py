# -*- coding: utf-8 -*-
"""W3 退场滞留探针：跑完目标用例后打印仍存活的线程与栈，定位解释器退出前 ~190s 等待源。"""
from __future__ import annotations

import faulthandler
import os
import sys
import threading
import time

ROOT = r"D:\eureka_agent"
sys.path.insert(0, os.path.join(ROOT, "modules"))

import pytest  # noqa: E402

t0 = time.time()
rc = pytest.main([
    "-q",
    os.path.join(ROOT, "modules", "模块0_核适配层", "test_u0_timing.py"),
    "-k", "test_stream_reconnects_after_kernel_eof",
])
print("pytest rc=%s elapsed=%.2fs" % (rc, time.time() - t0), flush=True)
for t in threading.enumerate():
    print("THREAD name=%s daemon=%s alive=%s" % (t.name, t.daemon, t.is_alive()), flush=True)
faulthandler.dump_traceback()
print("probe done at %.2fs" % (time.time() - t0), flush=True)
