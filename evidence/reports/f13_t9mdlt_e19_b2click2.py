# -*- coding: utf-8 -*-
"""f13 E19 B2 点击终验：agent-session-inputbar-shell 消失 + 返回控件在场 = 只读视图挂载。"""
import asyncio
import json
import sys
import time
from pathlib import Path

import requests
import websockets

CDP = "http://127.0.0.1:9333"
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9mdlt_e19_b2click2.json")

result = {"probe": "e19_b2_click_fix2", "captured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("渲染页未找到")


async def main():
    async with websockets.connect(get_page_ws(), max_size=80 * 1024 * 1024) as ws:
        mid = 0

        async def ev(expr, timeout=60):
            nonlocal mid
            mid += 1
            await ws.send(json.dumps({"id": mid, "method": "Runtime.evaluate",
                                      "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
            while True:
                msg = json.loads(await asyncio.wait_for(ws.recv(), timeout + 15))
                if msg.get("id") == mid:
                    r = msg.get("result", {})
                    if r.get("exceptionDetails"):
                        raise RuntimeError(json.dumps(r.get("exceptionDetails"), ensure_ascii=False)[:600])
                    return r.get("result", {}).get("value")

        read = ("(() => ({ inputbarShell: document.querySelectorAll('[data-testid=\"agent-session-inputbar-shell\"]').length,"
                " backBtn: [...document.querySelectorAll('button')].filter(b => (b.textContent||'').includes('返回')).length,"
                " u6presenter: document.querySelectorAll('[data-gov-block]').length }))()")

        base = await ev(read)
        result["baseline"] = base

        click = await ev(
            "(() => { const section = document.querySelector('[data-testid=\"delegated-section\"]');"
            " if (!section) return {clicked:false, reason:'no-section'};"
            " const cands = [...section.querySelectorAll('[title]')].filter(e => e.title && e.title.startsWith('task ·'));"
            " if (!cands.length) return {clicked:false, reason:'no-item'};"
            " cands[0].dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true}));"
            " return {clicked:true, title: cands[0].title}; })()"
        )
        result["click"] = click
        await asyncio.sleep(3)
        after = await ev(read)
        result["after_click"] = after

        # 只读视图挂载 = inputbar-shell 消失（基线>0 → 0）
        result["readonly_mounted"] = bool(
            click.get("clicked") and base.get("inputbarShell", 0) > 0 and after.get("inputbarShell", 1) == 0
        )

    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
