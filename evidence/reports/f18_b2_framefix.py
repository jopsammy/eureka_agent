# -*- coding: utf-8 -*-
"""F18 B2 · 合成器停帧恢复试验：Page.stopScreencast（幂等）——若并行支线探针开了
screencast 未 ack，帧缓冲塞满致合成器停帧（手册 F16-E1-1 已知机制）。"""
import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "f16_live"))
sys.path.insert(0, os.path.join(HERE, "f16_live", "pw_probe"))

from e1_cdp_lib import connect_page, get_page_target, log  # noqa: E402
from e2_human_input import cdp_lock  # noqa: E402


async def main():
    result = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    async with cdp_lock("f18_b2_framefix", expected_seconds=120):
        get_page_target()
        async with connect_page() as cdp:
            async def raf():
                await cdp.eval_js("(() => { window.__raf_n = 0; window.__raf_on = true; const c = () => { window.__raf_n++; if (window.__raf_on) requestAnimationFrame(c); }; requestAnimationFrame(c); return true; })()")
                await asyncio.sleep(1.2)
                return await cdp.eval_js("(() => { const n = window.__raf_n || 0; window.__raf_on = false; return n; })()")
            result["raf_before"] = await raf()
            log(f"raf before = {result['raf_before']}")

            # 幂等 stopScreencast
            try:
                r = await cdp.send("Page.stopScreencast", timeout=8)
                result["stop_screencast"] = "ok"
            except Exception as e:
                result["stop_screencast"] = f"err {str(e)[:120]}"
            await asyncio.sleep(1.5)
            result["raf_after_stop"] = await raf()
            log(f"raf after stopScreencast = {result['raf_after_stop']}")

            # 截图验证（captureScreenshot 之前挂）
            if result["raf_after_stop"] > 0:
                try:
                    shot = await cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 40}, timeout=15)
                    result["screenshot_ok"] = True
                except Exception as e:
                    result["screenshot_ok"] = f"err {str(e)[:120]}"

            print(json.dumps(result, ensure_ascii=False, indent=1))
    with open(os.path.join(HERE, "f18_b2_framefix.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)


sys.exit(asyncio.run(main()))
