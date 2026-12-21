# -*- coding: utf-8 -*-
"""f9 措辞层事件流微调复验（2026-09-22）：reload 页面载入新 dist → 重开面板 → 抓 C 区事件行新形态。"""
import asyncio
import json
import urllib.request

import websockets

RELOAD = "(() => { location.reload(); return 'RELOADING'; })()"
WAIT_CHAIN = "(() => !!document.querySelector('[data-blackbox=\"chain\"]'))()"
CLICK = """(() => {
  const chain = document.querySelector('[data-blackbox="chain"]');
  if (!chain) return 'NO_CHAIN';
  if (document.querySelector('[data-blackbox="panel"]')) return 'ALREADY_OPEN';
  chain.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  return 'CLICKED';
})()"""
HARVEST = """(() => {
  const panel = document.querySelector('[data-blackbox="panel"]');
  if (!panel) return JSON.stringify({ error: 'NO_PANEL' });
  const text = panel.innerText || '';
  const checks = {
    '裁决 deny': text.includes('裁决 deny'),
    '裁决 allow': text.includes('裁决 allow'),
    '裁决 受理·待人裁': text.includes('受理·待人裁'),
    '裁决 人裁·已批': text.includes('人裁·已批'),
    '派发中': text.includes('派发中'),
    '执行中': text.includes('执行中'),
    '执行成': text.includes('执行成'),
    '标注 进程重启': text.includes('标注 进程重启'),
    '治/gov 双写': text.includes('治/gov'),
    '旧冗余已消（不应再有 permission_裁决 permission_裁决）': !text.includes('permission_裁决 permission_裁决'),
    '旧长英文已消（不应再有 accepted:awaiting_human）': !text.includes('accepted:awaiting_human'),
    '旧长英文已消（不应再有 human_decision:decision_approved）': !text.includes('human_decision:decision_approved'),
  };
  // C 区事件行抽样（前 12 行原文）
  const lines = text.split('\\n').filter(l => /^#\\d/.test(l.trim()))
  const sample = [];
  for (let i = 0; i < lines.length && i < 12; i++) sample.push(lines[i].trim());
  return JSON.stringify({ checks, sample });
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
        print("reload:", await call(ws, 1, RELOAD))
        await asyncio.sleep(9)
        for _ in range(15):
            if await call(ws, 2, WAIT_CHAIN) == "true":
                break
            await asyncio.sleep(1.5)
        print("click:", await call(ws, 3, CLICK))
        await asyncio.sleep(3)
        out = json.loads(await call(ws, 4, HARVEST))
        print(json.dumps(out, ensure_ascii=False, indent=1))
        with open(r'd:\eureka_agent\test_reports\bb_verify_eventflow_zh_20260922.json', 'w', encoding='utf-8') as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
        failed = [k for k, v in out.get('checks', {}).items() if not v]
        print("VERDICT:", "PASS" if not failed else "FAIL:" + ";".join(failed))


asyncio.run(main())
