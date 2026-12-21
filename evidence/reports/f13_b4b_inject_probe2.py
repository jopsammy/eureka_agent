# -*- coding: utf-8 -*-
"""注入探针 v2：agents 视图（eureka 会话）——先 ESC 关浮层再注入，验证通路。"""
import asyncio
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
import websockets  # noqa: E402

from test_reports.f13_b3_lib import inject, now_ms  # noqa: E402
from test_reports.f13_b4_lib import cdp_eval_sync, cdp_page  # noqa: E402

NEEDLE = "f13-b4b-probe2-" + str(int(time.time()))[-6:]


def needle_sessions():
    import urllib.request
    out = []
    sess = json.loads(urllib.request.urlopen("http://127.0.0.1:4096/session", timeout=15).read())
    for s in sess:
        try:
            msgs = json.loads(urllib.request.urlopen(
                "http://127.0.0.1:4096/session/" + s["id"] + "/message", timeout=10).read())
        except Exception:
            continue
        for m in msgs:
            if (m.get("info") or {}).get("role") == "user":
                for p in m.get("parts", []):
                    if p.get("type") == "text" and NEEDLE in (p.get("text") or ""):
                        out.append({"sid": s["id"], "agent": s.get("agent")})
    return out


async def _ev(expr):
    import websockets
    page = cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == 1:
                return msg["result"]["result"]["value"]


async def main():
    print("href before:", await _ev("location.href"))
    await _ev("location.hash = '#/agents'")
    await asyncio.sleep(4)
    st = await _ev(r"""(() => ({href: location.href,
      taPh: (document.querySelector('textarea')||{}).placeholder||'',
      overlay: [...document.querySelectorAll('.ant-modal-wrap,.ant-drawer,[class*=overlay],[class*=Overlay]')].filter(e=>e.offsetParent!==null).length,
      badge: [...document.querySelectorAll('*')].filter(e=>e.children.length===0&&/项待裁决/.test(e.textContent||'')).map(e=>e.textContent.slice(0,30))}))()""")
    print("agents view state:", json.dumps(st, ensure_ascii=False))
    # ESC 关闭可能浮层
    await _ev(r"""(() => {document.body.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',code:'Escape',keyCode:27,bubbles:true})); return 'ESC';})()""")
    await asyncio.sleep(1)
    prompt = f"连通性探针（{NEEDLE}）：只回复一行「收到探针」，不要做任何其他事。"
    page = cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
        r = await inject(ws, 10, prompt)
    print("inject:", r, "needle:", NEEDLE)
    deadline = time.time() + 150
    hit = []
    while time.time() < deadline and not hit:
        hit = needle_sessions()
        time.sleep(4)
    print("needle_in_sessions:", hit or "NOT_FOUND")


if __name__ == "__main__":
    asyncio.run(main())
