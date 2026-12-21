# -*- coding: utf-8 -*-
"""F18 B2 · reload 后帧管线复测 + 稳定窗口守候探针。"""
import asyncio
import io
import json
import os
import sys
import time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "f16_live"))
sys.path.insert(0, os.path.join(HERE, "f16_live", "pw_probe"))

from e1_cdp_lib import connect_page, get_page_target, log  # noqa: E402
from e2_human_input import cdp_lock  # noqa: E402


async def main():
    result = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    async with cdp_lock("f18_b2_reframe", expected_seconds=90):
        get_page_target()
        async with connect_page() as cdp:
            await cdp.eval_js("(() => { window.__raf_n = 0; window.__raf_on = true; const c = () => { window.__raf_n++; if (window.__raf_on) requestAnimationFrame(c); }; requestAnimationFrame(c); return true; })()")
            await asyncio.sleep(1.4)
            result["raf_static"] = await cdp.eval_js("(() => { const n = window.__raf_n || 0; window.__raf_on = false; return n; })()")
            try:
                shot = await cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 40}, timeout=12)
                import base64
                p = os.path.join(HERE, "f18_b2_reframe.jpg")
                with open(p, "wb") as f:
                    f.write(base64.b64decode(shot["data"]))
                result["screenshot"] = "ok"
            except Exception as e:
                result["screenshot"] = f"err {str(e)[:100]}"
            result["page"] = await cdp.eval_js("(() => ({ hash: location.hash, store: !!window.store, delegatedSection: !!document.querySelector('[data-testid=\"delegated-section\"]') }))()")
            print(json.dumps(result, ensure_ascii=False, indent=1))
    with open(os.path.join(HERE, "f18_b2_reframe.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)


asyncio.run(main())
