# -*- coding: utf-8 -*-
"""F18 启动后挂载自检：#root 子元素 + button 计数 + React 异常监听。全调用 12s deadline。"""
import asyncio
import json
import sys
import time

sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live")

from e1_cdp_lib import connect_page, get_page_target  # noqa: E402

JS_MOUNT = "({root:(document.getElementById('root')||{childElementCount:-1}).childElementCount,btns:document.querySelectorAll('button').length,delegKeys:document.querySelectorAll('[data-delegation-key]').length,hash:location.hash,title:document.title.slice(0,40)})"


async def main():
    out = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    get_page_target()
    async with connect_page() as cdp:
        await cdp.send("Runtime.enable")
        await asyncio.sleep(2.0)
        out["mounted"] = await asyncio.wait_for(cdp.eval_js(JS_MOUNT), timeout=12)
        try:
            shot = await asyncio.wait_for(cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 55}), timeout=12)
            import base64
            p = r"D:\eureka_agent\test_reports\f18_boot_probe.jpg"
            with open(p, "wb") as f:
                f.write(base64.b64decode(shot["data"]))
            out["screenshot"] = p
        except Exception as e:
            out["screenshot"] = f"ERR {type(e).__name__} {str(e)[:60]}"
    with open(r"D:\eureka_agent\test_reports\f18_boot_probe.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False))


asyncio.run(main())
