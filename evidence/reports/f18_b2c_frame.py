# -*- coding: utf-8 -*-
"""F18 B2c · 帧管线复测（新实例 16:10）：rAF 计数 1.4s + Page.captureScreenshot 一次。
判定：rAF ≥10 帧 且 截图返回数据 ⇒ 帧管线活；否则死（各案帧证项标当前不可判定）。
产物：f18_b2c_frame.json (+ f18_b2c_frame.jpg 若活)
"""
import asyncio
import base64
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "f16_live"))
sys.path.insert(0, os.path.join(HERE, "f16_live", "pw_probe"))

from e1_cdp_lib import connect_page, get_page_target, log  # noqa: E402
from e2_human_input import cdp_lock  # noqa: E402
from e5_case_lib import ensure_dev_window_visible  # noqa: E402

EV_PATH = os.path.join(HERE, "f18_b2c_frame.json")

RAF_INSTALL_JS = r"""(() => {
  window.__b2c_raf_n = 0; window.__b2c_raf_on = true;
  const c = () => { window.__b2c_raf_n++; if (window.__b2c_raf_on) requestAnimationFrame(c); };
  requestAnimationFrame(c); return true;
})()"""
RAF_READ_JS = r"""(() => { const n = window.__b2c_raf_n || 0; window.__b2c_raf_on = false;
  return { frames: n, ms: 1400, visibility: document.visibilityState, hasFocus: document.hasFocus() }; })()"""


async def main():
    ev = json.load(open(EV_PATH, encoding="utf-8"))
    ev["ts_run"] = time.strftime("%Y-%m-%d %H:%M:%S")
    lock = cdp_lock("f18_b2c_frame", expected_seconds=120)
    try:
        await asyncio.wait_for(lock.__aenter__(), timeout=120)
    except asyncio.TimeoutError:
        ev["verdict"] = "当前不可判定（锁争用 >120s）"
        json.dump(ev, open(EV_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(json.dumps(ev, ensure_ascii=False, indent=1))
        return
    try:
        ev["window_preflight"] = ensure_dev_window_visible()
        get_page_target()
        async with connect_page() as cdp:
            # rAF 计数 1.4s
            await cdp.eval_js(RAF_INSTALL_JS, timeout=10)
            await asyncio.sleep(1.4)
            raf = await cdp.eval_js(RAF_READ_JS, timeout=10)
            ev["raf"] = raf
            log(f"raf = {raf}")
            # captureScreenshot 一次
            try:
                shot = await cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 60}, timeout=12)
                data = shot.get("data") or ""
                ev["screenshot"] = {"ok": bool(data), "bytes": len(data)}
                if data:
                    with open(os.path.join(HERE, "f18_b2c_frame.jpg"), "wb") as f:
                        f.write(base64.b64decode(data))
            except Exception as e:
                ev["screenshot"] = {"ok": False, "err": f"{type(e).__name__}: {str(e)[:120]}"}
            log(f"screenshot = {ev['screenshot']}")
        raf_ok = ev["raf"].get("frames", 0) >= 10
        shot_ok = bool(ev["screenshot"].get("ok"))
        ev["verdict"] = "帧管线活" if (raf_ok and shot_ok) else f"帧管线死（raf={raf.get('frames')} shot={ev['screenshot']}）"
    except Exception as e:
        ev["verdict"] = f"当前不可判定（{type(e).__name__}: {str(e)[:150]}）"
    finally:
        await lock.__aexit__(None, None, None)
    json.dump(ev, open(EV_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(ev, ensure_ascii=False, indent=1))


sys.exit(asyncio.run(main()))
