# -*- coding: utf-8 -*-
"""批6勘察2：无文本按钮（IDE 入口候选）+ 会话列表条目序 + 委派区容器。"""
import asyncio
import json
import urllib.request

import websockets

CDP = "http://127.0.0.1:9333"

PROBE = r"""
(() => {
  const out = {};
  // 1. 无文本按钮（图标按钮）：title / aria-label / data-testid
  out.iconButtons = [...document.querySelectorAll('button')]
    .filter(b => {
      const r = b.getBoundingClientRect();
      const t = (b.textContent || '').trim();
      return r.width > 0 && r.height > 0 && !t;
    })
    .map(b => ({
      title: b.title || b.getAttribute('aria-label') || b.getAttribute('data-testid') || '',
      cls: String(b.className).slice(0, 50),
      svg: b.querySelector('svg') ? (b.querySelector('svg').getAttribute('class') || 'svg') : ''
    }))
    .filter(x => x.title || x.cls)
    .slice(0, 25);
  // 2. 会话列表条目（左侧栏）：带 truncate 的会话名 span，取其顶层可点击容器
  const items = [...document.querySelectorAll('span.truncate')].filter(s => s.getBoundingClientRect().width > 0);
  out.sessionItems = items.slice(0, 15).map(s => {
    let host = s;
    for (let i = 0; i < 5 && host.parentElement; i++) {
      host = host.parentElement;
      if (host.hasAttribute('draggable') || /item|session|list/i.test(String(host.className))) break;
    }
    const r = host.getBoundingClientRect();
    return { text: (s.textContent || '').trim().slice(0, 16), y: Math.round(r.top), h: Math.round(r.height), hostCls: String(host.className).slice(0, 40) };
  });
  // 3. 委派区：含「委派」字样的元素 + 左下角区域
  const dlg = [...document.querySelectorAll('div,section')].filter(el => {
    const t = (el.textContent || '');
    return t.includes('委派') && t.length < 400 && el.getBoundingClientRect().width > 0;
  });
  out.delegation = dlg.slice(0, 5).map(el => {
    const r = el.getBoundingClientRect();
    return { text: (el.textContent || '').trim().slice(0, 60).replace(/\s+/g, ' '), top: Math.round(r.top), left: Math.round(r.left), w: Math.round(r.width) };
  });
  return JSON.stringify(out);
})()
"""


async def main() -> int:
    targets = json.loads(urllib.request.urlopen(CDP + "/json", timeout=3).read().decode("utf-8"))
    page = next((t for t in targets if t.get("type") == "page"), None)
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=8 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": PROBE, "returnByValue": True}}))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == 1:
                d = json.loads(msg["result"]["result"]["value"])
                print("== 图标按钮（IDE 入口候选）==")
                for b in d["iconButtons"]:
                    print(f"  title={b['title'] or '-':20} svg={b['svg'][:20]:22} cls={b['cls'][:36]}")
                print("== 会话条目（按 y 序）==")
                for s in sorted(d["sessionItems"], key=lambda x: x["y"]):
                    print(f"  y={s['y']:5} h={s['h']:3} | {s['text']:16} | {s['hostCls'][:32]}")
                print("== 委派区候选 ==")
                for x in d["delegation"]:
                    print(f"  top={x['top']:5} left={x['left']:5} w={x['w']:4} | {x['text'][:56]}")
                return 0


if __name__ == "__main__":
    asyncio.run(main())
