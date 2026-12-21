# -*- coding: utf-8 -*-
"""f13 E19 B2 点击修正轮：断言只读视图挂载（输入框消失 + 子会话消息注入）。"""
import asyncio
import json
import sys
import time
from pathlib import Path

import requests
import websockets

CDP = "http://127.0.0.1:9333"
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9mdlt_e19_b2click.json")

result = {"probe": "e19_b2_click_fix", "captured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}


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

        # 前置：输入框在场基线
        base = await ev("(() => ({ textareas: document.querySelectorAll('textarea').length,"
                        " inputs: document.querySelectorAll('form input').length }))()")
        result["baseline"] = base

        # 点击委派条目（DelegatedListItem 本体 = title 属性匹配的最近容器）
        click = await ev(
            "(() => { const section = document.querySelector('[data-testid=\"delegated-section\"]');"
            " if (!section) return {clicked:false, reason:'no-section'};"
            " const cands = [...section.querySelectorAll('[title]')].filter(e => e.title && e.title.startsWith('task ·'));"
            " if (!cands.length) return {clicked:false, reason:'no-item'};"
            " cands[0].dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true}));"
            " return {clicked:true, title: cands[0].title}; })()"
        )
        result["click"] = click
        await asyncio.sleep(2.5)

        after = await ev("(() => ({ textareas: document.querySelectorAll('textarea').length,"
                         " inputs: document.querySelectorAll('form input').length }))()")
        result["after_click"] = after
        # 只读视图挂载判据：输入框消失（subagentView 非空 → Inputbar 不渲染）
        result["readonly_view_mounted"] = (
            click.get("clicked") and after.get("textareas", 1) == 0 and base.get("textareas", 0) > 0
        )
        # 附加观测：只读视图返回按钮（若有）与子会话消息注入（消息区非空）
        msgs = await ev("(() => document.querySelectorAll('.agent-session-messages, [class*=session-message]').length)()")
        result["msg_zone_count"] = msgs

    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
