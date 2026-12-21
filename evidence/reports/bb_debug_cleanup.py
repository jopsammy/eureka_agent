"""debug-blackbox-bringup-flash · 现场清理：拆观察器 / 除标记 / 清输入框残留 'x'。"""

import asyncio
import json
import urllib.request

import websockets

CLEAN = r"""
(() => {
  const out = {};
  try { window.__bbObs?.disconnect(); window.__bbObs = null; out.obs = 'disconnected' } catch { out.obs = 'ERR' }
  try { document.querySelectorAll('[data-bb-mark]').forEach((el) => { delete el.dataset.bbMark }); out.marks = 'cleared' } catch { out.marks = 'ERR' }
  try {
    const ta = [...document.querySelectorAll('textarea')].find((t) => (t.placeholder || '').includes('在这里输入消息'));
    if (ta && ta.value === 'x') {
      const setter = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set;
      setter.call(ta, '');
      ta.dispatchEvent(new Event('input', { bubbles: true }));
      out.input = 'cleared';
    } else out.input = ta ? `unchanged(${JSON.stringify(ta?.value ?? null)})` : 'not-found';
  } catch { out.input = 'ERR' }
  out.bbAll = document.querySelectorAll('[data-blackbox]').length;
  return JSON.stringify(out);
})()
"""


async def main() -> None:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": CLEAN, "returnByValue": True}}))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == 1:
                print(json.dumps(json.loads(msg["result"]["result"]["value"]), ensure_ascii=False))
                break


asyncio.run(main())
