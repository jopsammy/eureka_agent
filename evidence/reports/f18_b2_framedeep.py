# -*- coding: utf-8 -*-
"""F18 B2 · 停帧深诊：① about:blank 对照（全局 vs 单页）② setWebLifecycleState active
③ 兜底 Emulation.setFocusEmulationEnabled(true)（批3.1 教训手法）。"""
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


async def raf_on(cdp):
    await cdp.eval_js("(() => { window.__raf_n = 0; window.__raf_on = true; const c = () => { window.__raf_n++; if (window.__raf_on) requestAnimationFrame(c); }; requestAnimationFrame(c); return true; })()")
    await asyncio.sleep(1.2)
    return await cdp.eval_js("(() => { const n = window.__raf_n || 0; window.__raf_on = false; return n; })()")


async def main():
    result = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    async with cdp_lock("f18_b2_framedeep", expected_seconds=180):
        # ① 全部 targets 清单 + client 数
        lst = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json", timeout=5).read())
        result["targets"] = [{"type": t.get("type"), "url": (t.get("url") or "")[:50],
                              "ws": bool(t.get("webSocketDebuggerUrl"))} for t in lst]

        get_page_target()
        async with connect_page() as cdp:
            # ② 5173 页：lifecycle 态 + 恢复试验
            try:
                result["set_lifecycle"] = await cdp.send("Page.setWebLifecycleState", {"state": "active"}, timeout=8)
                result["set_lifecycle"] = "ok"
            except Exception as e:
                result["set_lifecycle"] = f"err {str(e)[:120]}"
            await asyncio.sleep(1.0)
            result["raf_5173_after_lifecycle"] = await raf_on(cdp)
            log(f"5173 after lifecycle-active: {result['raf_5173_after_lifecycle']}")

            # ③ focus emulation（批3.1 手法）
            try:
                await cdp.send("Emulation.setFocusEmulationEnabled", {"enabled": True}, timeout=8)
                result["focus_emu"] = "ok"
            except Exception as e:
                result["focus_emu"] = f"err {str(e)[:120]}"
            await asyncio.sleep(1.0)
            result["raf_5173_after_focus"] = await raf_on(cdp)
            log(f"5173 after focus-emu: {result['raf_5173_after_focus']}")

        # ④ about:blank 对照
        blank = next((t["webSocketDebuggerUrl"] for t in lst if t.get("type") == "page" and not (t.get("url") or "")), None)
        if not blank:
            blank = next((t["webSocketDebuggerUrl"] for t in lst if t.get("type") == "page" and "about:blank" in (t.get("url") or "")), None)
        if blank:
            async with CDP(blank) as c2:
                try:
                    await c2.send("Runtime.enable", timeout=5)
                    result["raf_aboutblank"] = await raf_on(c2)
                except Exception as e:
                    result["raf_aboutblank"] = f"err {str(e)[:120]}"
                log(f"about:blank raf = {result.get('raf_aboutblank')}")

        print(json.dumps(result, ensure_ascii=False, indent=1))
    with open(os.path.join(HERE, "f18_b2_framedeep.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)


sys.exit(asyncio.run(main()))
