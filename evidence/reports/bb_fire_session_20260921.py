"""触发一条短会话消息（验证瀑布动态）：agents 页输入框注入文本 → 点发送 → 12s 后抓 DOM 行数增长与聚合行。"""
import asyncio
import json
import urllib.request

import websockets

SEND = """(() => {
  const ta = document.querySelector('textarea');
  if (!ta) return 'NO_TEXTAREA';
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, '用一句话回答：1+1=?');
  ta.dispatchEvent(new Event('input', { bubbles: true }));
  return 'FILLED';
})()"""

FIRE = """(() => {
  const ta = document.querySelector('textarea');
  if (!ta) return 'NO_TEXTAREA';
  const enter = new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true });
  ta.dispatchEvent(enter);
  return 'ENTER_SENT';
})()"""

DOM = """(() => {
  const panel = document.querySelector('[data-blackbox="panel"]');
  if (!panel) return JSON.stringify({ panel: false });
  const rows = [...panel.querySelectorAll('div')].filter((d) => {
    const sp = d.children;
    return sp.length >= 4 && sp[1] && /^#\\d+$/.test(sp[1].textContent || '');
  });
  const text = panel.innerText || '';
  const pick = (kw) => { const l = text.split('\\n').find((x) => x.includes(kw)); return l ? l.trim().slice(0, 70) : null; };
  return JSON.stringify({
    rows: rows.length,
    last3: rows.slice(-3).map((r) => r.textContent.trim().slice(0, 60)),
    cTitle: pick('EVENT FLOW')
  });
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
        print("fill:", await call(ws, 1, SEND))
        await asyncio.sleep(0.5)
        print("fire:", await call(ws, 2, FIRE))
        for i, wait in enumerate((4, 4, 6), start=3):
            await asyncio.sleep(wait)
            print(f"t+{sum((4,4,6)[:i-2])}s:", await call(ws, i, DOM))


asyncio.run(main())
