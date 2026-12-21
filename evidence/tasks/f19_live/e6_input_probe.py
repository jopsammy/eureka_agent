# -*- coding: utf-8 -*-
"""最小 Input 域可用性探针（诊断 case3 卡点）。"""
import asyncio
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live")

from e1_cdp_lib import connect_page, log  # noqa: E402


async def main():
    async with connect_page() as cdp:
        try:
            r = await cdp.send("Emulation.setFocusEmulationEnabled", {"enabled": True}, timeout=8)
            log(f"focus emulation ok: {r}")
        except Exception as e:
            log(f"focus emulation FAIL: {e}")
        try:
            r = await cdp.send("Input.dispatchMouseEvent", {
                "type": "mouseWheel", "x": 400, "y": 300, "deltaX": 0, "deltaY": -120}, timeout=8)
            log(f"input wheel ok: {r}")
        except Exception as e:
            log(f"input wheel FAIL: {type(e).__name__}: {e}")
        # 对照：点击类
        try:
            r = await cdp.send("Input.dispatchMouseEvent", {
                "type": "mouseMoved", "x": 400, "y": 300}, timeout=8)
            log(f"input move ok: {r}")
        except Exception as e:
            log(f"input move FAIL: {type(e).__name__}: {e}")


asyncio.run(main())
