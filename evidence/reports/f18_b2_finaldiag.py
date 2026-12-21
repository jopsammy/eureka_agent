# -*- coding: utf-8 -*-
"""F18 B2 · 停帧终诊：browser-level ① Tracing.end（悬挂 tracing 解除）② 新页 rAF 对照
③ Target.activateTarget(5173)（激活重置可见性）。"""
import asyncio
import json
import os
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "f16_live"))
sys.path.insert(0, os.path.join(HERE, "f16_live", "pw_probe"))

from e1_cdp_lib import CDP, connect_page, get_page_target, log  # noqa: E402
from e2_human_input import cdp_lock  # noqa: E402
import websockets  # noqa: E402


async def raf_on(cdp):
    await cdp.eval_js("(() => { window.__raf_n = 0; window.__raf_on = true; const c = () => { window.__raf_n++; if (window.__raf_on) requestAnimationFrame(c); }; requestAnimationFrame(c); return true; })()")
    await asyncio.sleep(1.2)
    return await cdp.eval_js("(() => { const n = window.__raf_n || 0; window.__raf_on = false; return n; })()")


async def main():
    result = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    async with cdp_lock("f18_b2_finaldiag", expected_seconds=200):
        # browser-level 连接
        ver = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json/version", timeout=5).read())
        bws = await websockets.connect(ver["webSocketDebuggerUrl"], max_size=64 * 1024 * 1024)
        bcdp = CDP(bws)
        try:
            # ① Tracing.end（无活跃 tracing 时报错——吞掉）
            try:
                r = await bcdp.send("Tracing.end", timeout=10)
                result["tracing_end"] = "ok"
            except Exception as e:
                result["tracing_end"] = f"err {str(e)[:120]}"

            # ② 新页对照
            newp = None
            try:
                newp = await bcdp.send("Target.createTarget", {"url": "about:blank"}, timeout=10)
                tid = newp["targetId"]
                await asyncio.sleep(1.0)
                # attach 新页测 rAF
                att = await bcdp.send("Target.attachToTarget", {"targetId": tid, "flatten": True}, timeout=8)
                sid = att["sessionId"]
                raf_js = "(() => { window.__raf_n = 0; window.__raf_on = true; const c = () => { window.__raf_n++; if (window.__raf_on) requestAnimationFrame(c); }; requestAnimationFrame(c); return true; })()"
                await bcdp.send("Runtime.evaluate", {"expression": raf_js}, session=sid, timeout=8)
                await asyncio.sleep(1.2)
                rr = await bcdp.send("Runtime.evaluate",
                                     {"expression": "(() => { const n = window.__raf_n || 0; window.__raf_on = false; return n; })()"},
                                     session=sid, timeout=8)
                result["newpage_raf"] = rr.get("result", {}).get("value")
            except Exception as e:
                result["newpage_raf"] = f"err {str(e)[:120]}"
            finally:
                if newp:
                    try:
                        await bcdp.send("Target.closeTarget", {"targetId": newp["targetId"]}, timeout=8)
                    except Exception:
                        pass

            # ③ activateTarget 5173
            target = get_page_target()
            try:
                await bcdp.send("Target.activateTarget", {"targetId": target["id"]}, timeout=8)
                result["activate"] = "ok"
            except Exception as e:
                result["activate"] = f"err {str(e)[:120]}"
            await asyncio.sleep(2.0)

            # ④ 5173 复测
            async with connect_page() as cdp:
                result["raf_5173_after"] = await raf_on(cdp)
                if result["raf_5173_after"] > 0:
                    try:
                        await cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 30}, timeout=12)
                        result["screenshot_ok"] = True
                    except Exception as e:
                        result["screenshot_ok"] = f"err {str(e)[:100]}"
        finally:
            await bcdp.close()
            await bws.close()
        print(json.dumps(result, ensure_ascii=False, indent=1))

    with open(os.path.join(HERE, "f18_b2_finaldiag.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)


sys.exit(asyncio.run(main()))
