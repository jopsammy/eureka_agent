"""B3 勘察2：导航 #/agents、找新建会话按钮、看会话列表结构。"""
import asyncio
import json
import urllib.request

import websockets

NAV = r"""(() => {
  location.hash = '#/agents';
  return 'NAV_SET';
})()"""

PROBE = r"""(() => {
  const out = { url: location.href, hasTextarea: !!document.querySelector('textarea') };
  const text = document.body.innerText || '';
  const lines = text.split('\n');
  // 找含 新建/New/会话 的可点击按钮
  const btns = [...document.querySelectorAll('button, a, [role="button"]')].map((b) => ({
    t: (b.innerText || b.getAttribute('aria-label') || b.title || '').trim().slice(0, 30),
    cls: String(b.className || '').slice(0, 60),
  })).filter((b) => b.t);
  out.newish = btns.filter((b) => /新建|新会话|New|创建/i.test(b.t)).slice(0, 10);
  out.headLines = lines.filter(Boolean).slice(0, 25);
  const msgNodes = document.querySelectorAll('[class*="message"]');
  out.msgNodeCount = msgNodes.length;
  out.msgClasses = [...new Set([...msgNodes].map((n) => String(n.className).slice(0, 70)))].slice(0, 8);
  return JSON.stringify(out);
})()"""


async def call(ws, id_, expr):
    await ws.send(json.dumps({"id": id_, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == id_:
            res = msg["result"]
            if "exceptionDetails" in res:
                raise RuntimeError(json.dumps(res["exceptionDetails"])[:400])
            return res["result"]["value"]


async def main() -> None:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50 * 1024 * 1024) as ws:
        print("nav:", await call(ws, 1, NAV))
        await asyncio.sleep(2.0)
        print(await call(ws, 2, PROBE))


asyncio.run(main())
