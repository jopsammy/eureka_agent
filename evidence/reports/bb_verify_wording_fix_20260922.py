# -*- coding: utf-8 -*-
"""f9 措辞层 P5b 专项三（修复复验）：C 区源标签双写（治/gov）+ 释文 title 属性存在性。"""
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

CHECK = """(() => {
  const panel = document.querySelector('[data-blackbox="panel"]');
  if (!panel) return JSON.stringify({ error: 'NO_PANEL' });
  const text = panel.innerText || '';
  const glossEls = [...panel.querySelectorAll('[title^="释："]')].map(e => (e.title || '').slice(0, 60));
  // C 区源标签抽查：治/gov 双写 + 无孤立单字「治」（时间轴列仍单字属 TIMELINE 窄位，单独统计）
  const dual = ['治/gov', '核/kernel', '监/watcher', '阀/gate', '环/ses'];
  const dualHit = dual.filter(d => text.includes(d));
  // A 区 ABSENT 行 title（原生 tooltip 属性，含 释：+ enabledWhen）
  const absentTitle = [...panel.querySelectorAll('[title]')].map(e => e.title).filter(t => t.includes('释：') && t.includes('ABSENT')).slice(0, 2);
  return JSON.stringify({ dualHit, glossCount: glossEls.length, glossSample: glossEls.slice(0, 3), absentTitle });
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
        await asyncio.sleep(3)
        out = json.loads(await call(ws, 2, CHECK))
        print(json.dumps(out, ensure_ascii=False, indent=1))
        with open(r'd:\eureka_agent\test_reports\bb_verify_wording_fix_20260922.json', 'w', encoding='utf-8') as f:
            json.dump(out, f, ensure_ascii=False, indent=1)


asyncio.run(main())
