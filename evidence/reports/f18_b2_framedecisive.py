# -*- coding: utf-8 -*-
"""F18 B2 · 决定性帧管线诊断：动画 rAF / screencast 帧流 / 输入事件 / 元素几何。"""
import asyncio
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
    async with cdp_lock("f18_b2_framedecisive", expected_seconds=150):
        get_page_target()
        async with connect_page() as cdp:
            # ① 动画驱动 rAF
            result["anim_start"] = await cdp.eval_js(ANIM_START_JS)
            await asyncio.sleep(1.6)
            result["anim_probe"] = await cdp.eval_js(
                "(() => (window.__e1probe ? { rafCount: window.__e1probe.rafCount, scrollerFound: window.__e1probe.scrollerFound } : null))()")
            await cdp.eval_js(ANIM_STOP_JS)
            log(f"anim raf = {result['anim_probe']}")

            # ② screencast 帧流
            frames = []
            q = cdp.listen("Page.screencastFrame")
            try:
                await cdp.send("Page.enable", timeout=8)
                await cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 30, "everyNthFrame": 1}, timeout=8)
                t0 = time.monotonic()
                while time.monotonic() - t0 < 3.0 and len(frames) < 60:
                    try:
                        ev = await asyncio.wait_for(q.get(), timeout=0.8)
                        frames.append({"ts": ev["params"]["metadata"]["timestamp"], "sid": ev["params"]["sessionId"],
                                       "data_len": len(ev["params"].get("data") or "")})
                        await cdp.send("Page.screencastFrameAck",
                                       {"sessionId": ev["params"]["sessionId"]}, timeout=5)
                    except asyncio.TimeoutError:
                        pass
            finally:
                try:
                    await cdp.send("Page.stopScreencast", timeout=5)
                except Exception:
                    pass
            result["screencast_frames"] = len(frames)
            if frames:
                result["screencast_first"] = frames[0]
                import base64
                # 保存首帧证据
                try:
                    shot = await cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 50, "fromSurface": False}, timeout=12)
                    with open(os.path.join(HERE, "f18_b2_fromsurface.jpg"), "wb") as f:
                        f.write(base64.b64decode(shot["data"]))
                    result["capture_fromSurface_false"] = "ok"
                except Exception as e:
                    result["capture_fromSurface_false"] = f"err {str(e)[:100]}"
            log(f"screencast frames = {len(frames)}")

            # ③ 输入事件试探：真实坐标点击「会话」tab → 观察 session items 出现（CDP Input 域 = trusted）
            try:
                tab_info = await cdp.eval_js(r"""(() => {
                  const bs = Array.from(document.querySelectorAll('button'));
                  const b = bs.find(x => (x.textContent || '').trim() === '会话');
                  if (!b) return null;
                  const r = b.getBoundingClientRect();
                  return { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) };
                })()""")
                result["input_target"] = tab_info
                if tab_info:
                    await cdp.send("Input.dispatchMouseEvent", {"type": "mousePressed", "x": tab_info["x"], "y": tab_info["y"], "button": "left", "clickCount": 1}, timeout=8)
                    await cdp.send("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": tab_info["x"], "y": tab_info["y"], "button": "left", "clickCount": 1}, timeout=8)
                    await asyncio.sleep(1.5)
                    result["input_effect_sessions"] = await cdp.eval_js(
                        "Array.from(document.querySelectorAll('[data-rfd-drag-handle-draggable-id]')).filter(e => /^session_\\d+_/.test(e.getAttribute('data-rfd-drag-handle-draggable-id') || '')).length")
            except Exception as e:
                result["input_dispatch"] = f"err {str(e)[:150]}"

            # ④ 元素几何（textarea / 侧栏按钮 / 视口）
            result["geom"] = await cdp.eval_js(r"""(() => {
              const ta = document.querySelector('textarea');
              const btns = Array.from(document.querySelectorAll('button')).map(b => ({
                t: (b.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 16),
                r: (r => ({ x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) }))(b.getBoundingClientRect()),
              })).filter(x => x.r.w > 0).slice(0, 12);
              return { vw: innerWidth, vh: innerHeight, textarea: ta ? ta.getBoundingClientRect().toJSON() : null,
                       visibility: document.visibilityState, hasFocus: document.hasFocus, buttons: btns };
            })()""")
            print(json.dumps(result, ensure_ascii=False, indent=1))

    with open(os.path.join(HERE, "f18_b2_framedecisive.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)


sys.exit(asyncio.run(main()))
