# -*- coding: utf-8 -*-
"""E5 fracture 前置排障：查页面可见性/焦点/rAF 速率；必要时恢复窗口状态（CDP Browser.setWindowBounds，非重启）。"""
import asyncio
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")

from e1_cdp_lib import connect_page, get_page_target, log
from e2_human_input import cdp_lock

PROBE_JS = r"""(() => ({
  visibility: document.visibilityState,
  hasFocus: document.hasFocus(),
  hidden: document.hidden,
}))()"""

RAF_RATE_JS = r"""(() => new Promise((res) => {
  let n = 0; const t0 = performance.now();
  function tick() { n++; if (performance.now() - t0 < 2000) requestAnimationFrame(tick); else res({ rafCount: n, ms: performance.now() - t0, fps: n / ((performance.now() - t0) / 1000) }); }
  requestAnimationFrame(tick);
}))()"""


async def main():
    async with cdp_lock("e5_fracture_diag", expected_seconds=120):
        target = get_page_target()
        async with connect_page() as cdp:
            st = await cdp.eval_js(PROBE_JS)
            log(f"page state: {st}")
            # CDP 窗口状态查询（Browser 域）
            try:
                win = await cdp.send("Browser.getWindowForTarget", timeout=10)
                log(f"window: {win.get('bounds')}")
                bounds = win.get("bounds", {})
                if bounds.get("windowState") in ("minimized", "fullscreen"):
                    await cdp.send("Browser.setWindowBounds", {
                        "windowId": win["windowId"], "bounds": {"windowState": "normal"}}, timeout=10)
                    log("windowState -> normal (un-minimized via CDP)")
            except Exception as e:
                log(f"Browser domain: {e}")
            await cdp.send("Emulation.setFocusEmulationEnabled", {"enabled": True})
            try:
                await cdp.send("Page.bringToFront", timeout=10)
                log("Page.bringToFront sent")
            except Exception as e:
                log(f"bringToFront: {e}")
            st2 = await cdp.eval_js(PROBE_JS)
            log(f"page state after: {st2}")
            rate = await cdp.eval_js(RAF_RATE_JS, timeout=10)
            log(f"rAF rate: {rate}")


asyncio.run(main())
