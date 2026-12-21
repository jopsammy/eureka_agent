# -*- coding: utf-8 -*-
"""批6 活测第三轮：委派条目定位 + 子会话进出返回（修 IIFE 包裹 bug）。"""
import asyncio
import json
import urllib.request

import websockets

CDP = "http://127.0.0.1:9333"

# 委派条目 = SectionTitle 的兄弟层
DELEG_ITEMS = r"""
(() => {
  const title = document.querySelector('[data-insp-path*="SectionTitle"]');
  if (!title) return JSON.stringify({ found: false });
  const parent = title.parentElement;
  const sibs = [...parent.children].filter(c => c !== title && c.getBoundingClientRect().height > 10);
  return JSON.stringify({
    found: true,
    parentInsp: (parent.getAttribute('data-insp-path') || '').slice(0, 60),
    siblings: sibs.map(c => {
      const r = c.getBoundingClientRect();
      return { tag: c.tagName, h: Math.round(r.height), text: (c.textContent || '').trim().slice(0, 40).replace(/\s+/g, ' '), insp: (c.getAttribute('data-insp-path') || '').slice(-50) };
    })
  });
})()"""

CLICK_GEASS = r"""
(() => {
  const title = document.querySelector('[data-insp-path*="SectionTitle"]');
  if (!title) return 'NO_TITLE';
  const parent = title.parentElement;
  const sib = [...parent.children].find(c => c !== title && /Geass/i.test(c.textContent || ''));
  if (!sib) return 'NO_GEASS_SIB';
  // 最深可点元素
  let target = sib;
  const leaves = [...sib.querySelectorAll('*')].filter(el => el.getBoundingClientRect().height > 8 && el.children.length <= 2);
  if (leaves.length) target = leaves.sort((a, b) => (a.textContent || '').length - (b.textContent || '').length)[0];
  target.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  return 'ENTERED|' + target.tagName + '|' + String(target.className).slice(0, 26);
})()"""

VIEW = r"""
(() => {
  const dlgBtn = [...document.querySelectorAll('button')].find(b => (b.textContent || '').includes('在委派区查看'));
  const ta = document.querySelector('textarea');
  const heads = [...document.querySelectorAll('h1,h2,h3')].map(x => (x.textContent || '').trim().slice(0, 22)).filter(Boolean).slice(0, 5);
  const back = [...document.querySelectorAll('button,[role="button"]')].filter(el => {
    const t = ((el.textContent || '') + (el.title || '')).trim();
    return /返回/.test(t) && el.getBoundingClientRect().width > 0;
  }).slice(0, 3).map(el => (el.textContent || el.title || '').trim().slice(0, 10));
  return JSON.stringify({ hash: location.hash, dlgBtn: !!dlgBtn, ta: !!ta, heads, back });
})()"""

BACK = r"""
(() => {
  const b = [...document.querySelectorAll('button,[role="button"]')].filter(el => {
    const t = ((el.textContent || '') + (el.title || '')).trim();
    return /返回/.test(t) && el.getBoundingClientRect().width > 0;
  })[0];
  if (b) { b.dispatchEvent(new MouseEvent('click', { bubbles: true })); return 'BACK_BTN:' + (b.textContent || b.title || '').trim().slice(0, 12); }
  return 'NO_BACK_BTN';
})"""


async def call(ws, expr):
    await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == 1:
            v = msg.get("result", {}).get("result", {}).get("value")
            if isinstance(v, dict):
                return json.dumps(v, ensure_ascii=False)
            return v


async def main() -> int:
    targets = json.loads(urllib.request.urlopen(CDP + "/json", timeout=3).read().decode("utf-8"))
    page = next(t for t in targets if t.get("type") == "page")
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=16 * 1024 * 1024) as ws:
        print("== [实验3r3] 委派条目 ==")
        d = json.loads(await call(ws, DELEG_ITEMS))
        print("  ", json.dumps(d, ensure_ascii=False)[:600])

        print("\n== [实验4r3] 子会话进出返回 ==")
        v0 = json.loads(await call(ws, VIEW))
        print("  before:", json.dumps(v0, ensure_ascii=False))
        print("  enter :", await call(ws, CLICK_GEASS))
        await asyncio.sleep(3)
        v1 = json.loads(await call(ws, VIEW))
        print("  inView:", json.dumps(v1, ensure_ascii=False))
        r = await call(ws, BACK)
        print("  back  :", r)
        if r == "NO_BACK_BTN":
            await ws.send(json.dumps({"id": 2, "method": "Page.navigate",
                                      "params": {"url": "javascript:history.back()"}}))
            print("  back  : fallback history.back()")
        await asyncio.sleep(2)
        v2 = json.loads(await call(ws, VIEW))
        print("  after :", json.dumps(v2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    asyncio.run(main())
