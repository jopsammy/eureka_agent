# -*- coding: utf-8 -*-
"""f9 措辞层 P5b 实机验证（2026-09-22）：面板五区/成员显示名/顶栏/判词读数/行宽 256px/链 hover 首行/释文。

先例 = bb_open_panel_20260921.py（CDP 9333，Runtime.evaluate）。
证据 = 面板 innerText 关键措辞断言 + A 区行宽 DOM 实测 + 链 hover tooltip 抓取。
"""
import asyncio
import json
import sys
import urllib.request

import websockets

NAV = """(() => { if (!location.hash.includes('agents')) { location.hash = '#/agents'; return 'NAVIGATED'; } return 'ALREADY'; })()"""
WAIT_CHAIN = "(() => !!document.querySelector('[data-blackbox=\"chain\"]'))()"
CLICK = """(() => {
  const chain = document.querySelector('[data-blackbox="chain"]');
  if (!chain) return 'NO_CHAIN';
  if (document.querySelector('[data-blackbox="panel"]')) return 'ALREADY_OPEN';
  chain.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  return 'CLICKED';
})()"""

# 面板 innerText 全文 + A 区行宽实测 + 顶栏
HARVEST = """(() => {
  const panel = document.querySelector('[data-blackbox="panel"]');
  if (!panel) return JSON.stringify({ error: 'NO_PANEL' });
  const text = panel.innerText || '';
  // A 区行宽实测：找含「◆ 成员名」的最小行元素（A 区行首 ◆/◇）
  const rows = [];
  const walker = document.createTreeWalker(panel, NodeFilter.SHOW_ELEMENT);
  let el;
  while ((el = walker.nextNode())) {
    const t = (el.textContent || '');
    if (/^[◆◇][^◆◇]{1,24}$/.test(t) && el.children.length <= 1) {
      const r = el.getBoundingClientRect();
      rows.push({ text: t.trim(), w: Math.round(r.width), scrollW: el.scrollWidth, clientW: el.clientWidth });
    }
  }
  // 右栏（A 区容器）宽度
  let rightCol = null;
  const cols = [...panel.querySelectorAll('div')].filter(d => d.getBoundingClientRect().width > 240 && d.getBoundingClientRect().width < 300);
  if (cols.length) rightCol = Math.round(cols[0].getBoundingClientRect().width);
  return JSON.stringify({ text, rows, rightCol });
})()"""

# 链 hover：对链容器派发 mouseover，抓 tooltip 首行（计数白描/判词）
HOVER = """(async () => {
  const chain = document.querySelector('[data-blackbox="chain"]');
  if (!chain) return JSON.stringify({ error: 'NO_CHAIN' });
  chain.dispatchEvent(new MouseEvent('mouseover', { bubbles: true }));
  chain.dispatchEvent(new MouseEvent('mouseenter', { bubbles: true }));
  await new Promise(r => setTimeout(r, 700));
  // tooltip：fixed/absolute 定位且含「项在位 / 全链在位 / 项不明 / 项不在」的元素
  let tip = null;
  for (const el of document.querySelectorAll('div,pre,span')) {
    const t = el.innerText || '';
    if (/全链在位|项在位/.test(t) && (getComputedStyle(el).position === 'fixed' || getComputedStyle(el).position === 'absolute')) {
      if (tip === null || t.length < tip.length) tip = t;
    }
  }
  return JSON.stringify({ tip });
})()"""

CHECKS = [
    'A · 链位 / PROCESS BUS', 'B · 语环 / SESSION RING', 'C · 事件 / EVENT FLOW',
    'D · 模块 / MODULE MATRIX', 'E · 闸门 / GATE',
    '已活 UPTIME', '采于', '锁定根 LOCK ROOT', '末条 LAST', 'PENDING',
    '主 APP', '核 KRL', '桥 BRG', '渲 RND', '监 WCH', '启 DEV',
    '脉距 PULSE AGE', '探于', '有应答', '格中',
]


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
        print("nav:", await call(ws, 1, NAV))
        for _ in range(20):
            if await call(ws, 2, WAIT_CHAIN) == "true":
                break
            await asyncio.sleep(1.5)
        print("click:", await call(ws, 3, CLICK))
        await asyncio.sleep(2.5)
        harvest = json.loads(await call(ws, 4, HARVEST))
        if 'error' in harvest:
            print("HARVEST_FAIL", harvest)
            sys.exit(2)
        text = harvest['text']
        results = {c: (c in text) for c in CHECKS}
        missing = [c for c, ok in results.items() if not ok]
        hover = json.loads(await call(ws, 5, HOVER))
        out = {
            "checks": results,
            "missing": missing,
            "rows_width": harvest.get('rows'),
            "right_col_px": harvest.get('rightCol'),
            "hover_tip": hover.get('tip'),
            "panel_text_head": text[:400],
        }
        print(json.dumps(out, ensure_ascii=False, indent=1))
        with open(r'd:\eureka_agent\test_reports\bb_verify_wording_20260922.json', 'w', encoding='utf-8') as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
        ok = not missing
        print("VERDICT:", "PASS" if ok else "MISSING:" + ",".join(missing))


asyncio.run(main())
