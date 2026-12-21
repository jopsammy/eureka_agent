# -*- coding: utf-8 -*-
"""F18 B2 · rAF 健康诊断 v2：动画驱动测帧管线（静态页 rAF=0 是合法态——手册陷阱⑧），
+ 截图看 UI 实况（诊断 tab 点击超时）。"""
import asyncio
import base64
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "f16_live"))
sys.path.insert(0, os.path.join(HERE, "f16_live", "pw_probe"))

from e1_cdp_lib import ANIM_START_JS, connect_page, get_page_target, log  # noqa: E402
from e2_human_input import cdp_lock  # noqa: E402

ANIM_STOP_JS = "(() => { if (window.__e1probe) { window.__e1probe.running = false; const d = document.getElementById('__e1_anim'); if (d) d.remove(); } return true; })()"


async def main():
    result = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    async with cdp_lock("f18_b2_rafdiag", expected_seconds=120):
        get_page_target()
        async with connect_page() as cdp:
            # 静态 rAF（对照）
            await cdp.eval_js("(() => { window.__raf_n = 0; window.__raf_on = true; const c = () => { window.__raf_n++; if (window.__raf_on) requestAnimationFrame(c); }; requestAnimationFrame(c); return true; })()")
            await asyncio.sleep(1.2)
            result["raf_static"] = await cdp.eval_js("(() => { const n = window.__raf_n || 0; window.__raf_on = false; return n; })()")

            # 动画驱动 rAF（E1 手法）
            result["anim_start"] = await cdp.eval_js(ANIM_START_JS)
            await asyncio.sleep(1.6)
            probe = await cdp.eval_js("(() => (window.__e1probe ? { rafCount: window.__e1probe.rafCount, scrollerFound: window.__e1probe.scrollerFound, runningMs: Math.round(performance.now() - window.__e1probe.t0) } : null))()")
            result["anim_probe"] = probe
            await cdp.eval_js(ANIM_STOP_JS)

            # UI 实况：按钮清单（侧栏 tabs）+ 截图
            result["buttons"] = await cdp.eval_js(r"""(() => Array.from(document.querySelectorAll('button')).slice(0, 24).map((b, i) => ({
              i, text: (b.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 24),
              insp: b.getAttribute('data-insp-path') ? b.getAttribute('data-insp-path').split(':').slice(0, 3).join(':') : null,
              rect: (r => ({ x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) }))(b.getBoundingClientRect()),
            })))()""")
            shot = await cdp.send("Page.captureScreenshot", {"format": "png"}, timeout=15)
            p = os.path.join(HERE, "f18_b2_rafdiag.png")
            with open(p, "wb") as f:
                f.write(base64.b64decode(shot["data"]))
            result["screenshot"] = p
            result["ok"] = bool(probe and probe.get("rafCount", 0) >= 60)
            print(json.dumps(result, ensure_ascii=False, indent=1))

    with open(os.path.join(HERE, "f18_b2_rafdiag.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    log("done")


sys.exit(asyncio.run(main()))
