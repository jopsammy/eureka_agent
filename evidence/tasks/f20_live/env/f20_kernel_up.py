# -*- coding: utf-8 -*-
"""F20 — 经 CDP 触发 window.api.kernel.ensureReady() 拉起核（correct: prewarm 先行）。

背景（2026-10-08）：dev 的 CDP 存在「空 url page target」未 spawn renderer ⇒ 直接
playwright connect_over_cdp 恒超时（180s 悬挂 = 「agent 呆住」根因）。修复 = 先
pw_prewarm.prewarm() 唤醒空页（对空页发一次 Page.navigate(about:blank)），再 connect。
本脚本用既有 pw_lib.pw_connect（已内建 prewarm + timeout），对 5173 页 evaluate ensureReady。
用法: python -X utf8 f20_kernel_up.py [cdp_endpoint] [expect_kernel_port]
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import time

PW_LIB_DIR = r"d:\eureka_agent\test_reports\f16_live\pw_probe"
sys.path.insert(0, PW_LIB_DIR)

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from pw_lib import pw_connect, ev  # noqa: E402

ENDPOINT = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:9333"
EXPECT = int(sys.argv[2]) if len(sys.argv) > 2 else None


async def main():
    t0 = time.monotonic()
    print("[%s] connecting (prewarm built-in) ..." % time.strftime("%H:%M:%S"), flush=True)
    async with pw_connect(timeout_ms=25000) as w:
        print("connected; page=%s" % (w.page.url if w.page else None), flush=True)
        has = await ev(w.page, "() => !!(window.api && window.api.kernel && window.api.kernel.ensureReady)",
                       timeout_ms=10000)
        print("api.kernel.ensureReady present = %s" % has, flush=True)
        r = await ev(w.page, "window.api.kernel.ensureReady()", timeout_ms=150000)
        print("ensureReady -> %s" % str(r)[:400], flush=True)
    print("done in %.1fs" % (time.monotonic() - t0), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
