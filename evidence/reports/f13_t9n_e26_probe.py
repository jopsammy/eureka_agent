# -*- coding: utf-8 -*-
"""E26 活测辅助：探测 agents 页 DOM 实况（agent 列表/会话列表可定位特征）。"""
import asyncio
import json
import sys
import requests
import websockets

CDP = "http://127.0.0.1:9333"


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("渲染页 target 未找到")


async def main():
    async with websockets.connect(get_page_ws(), max_size=80 * 1024 * 1024) as ws:
        mid = 0

        async def ev(expr):
            nonlocal mid
            mid += 1
            await ws.send(json.dumps({"id": mid, "method": "Runtime.evaluate",
                                      "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
            while True:
                msg = json.loads(await asyncio.wait_for(ws.recv(), 60))
                if msg.get("id") == mid:
                    if "error" in msg:
                        return {"cdp_error": msg["error"]}
                    if msg.get("result", {}).get("exceptionDetails"):
                        return {"js_error": msg["result"]["exceptionDetails"].get("exception", {}).get("description", "")[:400]}
                    return msg.get("result", {}).get("result", {}).get("value")

        probe = await ev("""(() => {
          const titles = Array.from(document.querySelectorAll('[title]')).map(el => ({
            tag: el.tagName, cls: (el.className||'').toString().slice(0,60), title: el.getAttribute('title').slice(0,50)
          })).filter(x => x.title.includes('E26') || x.title.includes('会话') || x.title.includes('agent_'));
          return {
            href: location.href,
            e26_titles: titles.slice(0, 10),
            all_title_count: document.querySelectorAll('[title]').length,
            sample_titles: Array.from(document.querySelectorAll('[title]')).slice(0, 25).map(el => el.getAttribute('title').slice(0,40)),
            agentish: Array.from(document.querySelectorAll('[data-testid]')).map(el => el.getAttribute('data-testid')).filter((v,i,a)=>a.indexOf(v)===i).slice(0, 40)
          };
        })()""")
        print(json.dumps(probe, ensure_ascii=False, indent=2))

asyncio.run(main())
