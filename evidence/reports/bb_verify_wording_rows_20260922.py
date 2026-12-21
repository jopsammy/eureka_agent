# -*- coding: utf-8 -*-
"""f9 措辞层 P5b 专项二：A 区行宽 256px 实测 + hover 释文（释：）存在性。"""
import asyncio
import json
import urllib.request

import websockets

CLICK = """(() => {
  const chain = document.querySelector('[data-blackbox="chain"]');
  if (!chain) return 'NO_CHAIN';
  if (document.querySelector('[data-blackbox="panel"]')) return 'ALREADY_OPEN';
  chain.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  return 'CLICKED';
})()"""

# A 区行宽：含「◆/◇ + 成员显示名」的复合行元素（宽度 + ellipsis 触发）
ROWS = """(() => {
  const panel = document.querySelector('[data-blackbox="panel"]');
  if (!panel) return JSON.stringify({ error: 'NO_PANEL' });
  const members = ['主 APP','核 KRL','桥 BRG','渲 RND','监 WCH','启 DEV'];
  const rows = [];
  const walker = document.createTreeWalker(panel, NodeFilter.SHOW_ELEMENT);
  let el;
  while ((el = walker.nextNode())) {
    const t = (el.textContent || '');
    if (t.includes('◆') || t.includes('◇')) {
      for (const m of members) {
        if (t.includes(m) && t.includes('探于')) {
          const r = el.getBoundingClientRect();
          const cs = getComputedStyle(el);
          rows.push({ head: t.slice(0, 26).replace(/\\s+/g, ' '), w: Math.round(r.width),
                      scrollW: el.scrollWidth, clientW: el.clientWidth,
                      ellipsis: cs.textOverflow === 'ellipsis' && el.scrollWidth > el.clientWidth });
          break;
        }
      }
    }
  }
  return JSON.stringify({ rows });
})()"""

# hover 释文：链 hover tooltip 全文（最长匹配 = 完整 tooltip，验证「释：」在词上/行上的呈现）
HOVER_FULL = """(async () => {
  const chain = document.querySelector('[data-blackbox="chain"]');
  if (!chain) return JSON.stringify({ error: 'NO_CHAIN' });
  chain.dispatchEvent(new MouseEvent('mouseover', { bubbles: true }));
  await new Promise(r => setTimeout(r, 700));
  let best = null;
  for (const el of document.querySelectorAll('div')) {
    const t = el.innerText || '';
    if (/项在位|全链在位/.test(t) && getComputedStyle(el).position !== 'static') {
      if (best === null || t.length > best.length) best = t;
    }
  }
  const hasGloss = best !== null && best.includes('释：');
  return JSON.stringify({ tip: best, hasGloss });
})()"""


async def call(ws, id_, expr):
    await ws.send(json.dumps({"id": id_, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
    while True:
        m = json.loads(await ws.recv())
        if m.get("id") == id_:
            return m["result"]["result"]["value"]


async def main() -> None:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
        print("click:", await call(ws, 1, CLICK))
        await asyncio.sleep(2)
        rows = json.loads(await call(ws, 2, ROWS))
        hover = json.loads(await call(ws, 3, HOVER_FULL))
        print(json.dumps({**rows, **hover}, ensure_ascii=False, indent=1))
        with open(r'd:\eureka_agent\test_reports\bb_verify_wording_rows_20260922.json', 'w', encoding='utf-8') as f:
            json.dump({**rows, **hover}, f, ensure_ascii=False, indent=1)


asyncio.run(main())
