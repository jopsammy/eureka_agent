# -*- coding: utf-8 -*-
"""批6勘察：agents 页 UI 结构（IDE 入口/会话列表/委派区 DOM 锚点）。"""
import asyncio
import json
import urllib.request

import websockets

CDP = "http://127.0.0.1:9333"

PROBE = r"""
(() => {
  const out = { url: location.hash };
  // 1. 全页可见按钮/可点击元素文本（找 IDE 入口）
  const clickables = [...document.querySelectorAll('button, [role="button"], a, [class*="nav" i] span, li')]
    .filter(el => {
      const r = el.getBoundingClientRect();
      const t = (el.textContent || '').trim();
      return r.width > 0 && r.height > 0 && t && t.length <= 12;
    })
    .slice(0, 60)
    .map(el => ({ tag: el.tagName, text: (el.textContent || '').trim().slice(0, 12), cls: String(el.className).slice(0, 40) }));
  out.clickables = clickables;
  return JSON.stringify(out);
})()
"""


async def main() -> int:
    targets = json.loads(urllib.request.urlopen(CDP + "/json", timeout=3).read().decode("utf-8"))
    page = next((t for t in targets if t.get("type") == "page"), None)
    if page is None:
        print("[ERROR] no page")
        return 1
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=8 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": PROBE, "returnByValue": True}}))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == 1:
                val = msg.get("result", {}).get("result", {}).get("value")
                d = json.loads(val)
                print("url:", d["url"])
                seen = set()
                for c in d["clickables"]:
                    k = c["tag"] + "|" + c["text"]
                    if k in seen:
                        continue
                    seen.add(k)
                    print(f"  {c['tag']:6} | {c['text']:14} | {c['cls'][:38]}")
                return 0


if __name__ == "__main__":
    asyncio.run(main())
