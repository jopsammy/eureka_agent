# -*- coding: utf-8 -*-
"""OB-28 器械诊断：搜索 hits=0 归因（activeRoot 指向 / rg 降级慢 / 未触发）。只读。"""
import asyncio
import json
import sys
import time

import requests
import websockets

CDP = "http://127.0.0.1:9333"
SEARCH = "live-v2-0-1789162321726"

FIBER_SEARCHBAR = (
    "(() => {"
    " const rootEl = document.getElementById('root');"
    " const key = Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));"
    " const seen = new Set(); const stack = [rootEl[key]];"
    " let sb = null;"
    " while (stack.length && seen.size < 90000) {"
    "  const f = stack.pop(); if (!f || seen.has(f)) continue; seen.add(f);"
    "  const p = f.memoizedProps;"
    "  if (p && typeof p === 'object' && 'root' in p && 'onSearch' in p && !sb) {"
    "   sb = { rootProp: p.root }; }"
    "  if (f.child) stack.push(f.child); if (f.sibling) stack.push(f.sibling);"
    " }"
    " return { searchBar: sb }; })()"
)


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
                                      "params": {"expression": expr, "awaitPromise": True,
                                                 "returnByValue": True, "timeout": timeout * 1000}}))
            while True:
                msg = json.loads(await asyncio.wait_for(ws.recv(), timeout + 15))
                if msg.get("id") == mid:
                    res = msg.get("result", {})
                    if res.get("exceptionDetails"):
                        raise RuntimeError("JS exception: " + json.dumps(res.get("exceptionDetails"), ensure_ascii=False)[:1200])
                    return res.get("result", {}).get("value")

        sb = await ev(FIBER_SEARCHBAR, timeout=90)
        print("[searchbar_fiber]", json.dumps(sb, ensure_ascii=False), flush=True)

        # 触发搜索（input 事件）后 90s 长窗观察
        r = await ev(
            "(async () => { const i = document.querySelector('[data-testid=\"ide-panel-search-input\"]');"
            " i.focus();"
            " Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set.call(i,'');"
            " i.dispatchEvent(new Event('input',{bubbles:true}));"
            " await new Promise(r=>setTimeout(r,500));"
            f" Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set.call(i,{json.dumps(SEARCH)});"
            " i.dispatchEvent(new Event('input',{bubbles:true}));"
            " return {inputValue: i.value}; })()", timeout=15)
        print("[input_set]", json.dumps(r, ensure_ascii=False), flush=True)

        t0 = time.time()
        while time.time() - t0 < 90:
            v = await ev(
                "(() => ({ hits: document.querySelectorAll('[data-testid=\"ide-panel-search-hit\"]').length,"
                " resultsBox: !!document.querySelector('[data-testid=\"ide-panel-search-results\"]'),"
                " slowBanner: !!document.querySelector('[data-testid=\"ide-panel-search-slow\"]') }))()")
            print(f"[t={round(time.time()-t0,1)}]", json.dumps(v), flush=True)
            if v.get("hits", 0) > 0:
                break
            await asyncio.sleep(5)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
