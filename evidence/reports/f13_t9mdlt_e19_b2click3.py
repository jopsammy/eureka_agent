# -*- coding: utf-8 -*-
"""f13 E19 B2 点击闭环终验：SubagentViewHeader 在场 = 只读视图挂载 + 返回后回主视图。"""
import asyncio
import json
import sys
import time
from pathlib import Path

import requests
import websockets

CDP = "http://127.0.0.1:9333"
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9mdlt_e19_b2click3.json")

result = {"probe": "e19_b2_click_fix3", "captured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}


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

        # SubagentViewHeader 的 DOM 特征：fiber 找组件 + 只读消息区 key 形态
        # 简化观测：文档中「沙箱写 md 文件 A」只读头（SubagentViewHeader 会渲染子会话名）
        read = ("(() => ({ headerHit: [...document.querySelectorAll('div,span,h1,h2,h3')]"
                ".filter(e => e.children.length===0 && /沙箱写 md 文件|Homura/.test((e.textContent||''))).length,"
                " inputbarShell: document.querySelectorAll('[data-testid=\"agent-session-inputbar-shell\"]').length }))()")
        s_before = await ev(read)
        result["state_now"] = s_before
        # 当前 = 只读视图（第一轮点击挂载）。SubagentViewHeader 应在场（headerHit>0 且 shell=0）
        result["readonly_already_mounted"] = (s_before.get("inputbarShell") == 0 and s_before.get("headerHit", 0) > 0)

        # 点击条目（只读态下再点——应切到另一个子会话视图）
        click = await ev(
            "(() => { const section = document.querySelector('[data-testid=\"delegated-section\"]');"
            " if (!section) return {clicked:false};"
            " const cands = [...section.querySelectorAll('[title]')].filter(e => e.title && (e.title.startsWith('task ·') || e.title === 'Homura'));"
            " if (!cands.length) return {clicked:false, reason:'no-item'};"
            " const t = cands[cands.length-1];"
            " t.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true}));"
            " return {clicked:true, title:t.title}; })()"
        )
        result["click_again"] = click
        await asyncio.sleep(3)
        s_after = await ev(read)
        result["after"] = s_after

        # 返回主会话（back 控件——fiber 里 SubagentViewHeader onBack；DOM 找箭头/返回按钮）
        back = await ev(
            "(() => { const cands = [...document.querySelectorAll('button')].filter(b => {"
            " const t = (b.textContent||'').trim(); const aria = b.getAttribute('aria-label')||'';"
            " return t.length < 8 && /返回|back|←|‹|退出/i.test(t + aria); });"
            " if (!cands.length) return {clicked:false, n:0};"
            " cands[0].dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true}));"
            " return {clicked:true, n:cands.length}; })()"
        )
        result["back_click"] = back
        await asyncio.sleep(2)
        s_final = await ev(read)
        result["final"] = s_final
        # 回主视图 = inputbar-shell 回场
        result["returned_to_main"] = s_final.get("inputbarShell", 0) > 0

    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
