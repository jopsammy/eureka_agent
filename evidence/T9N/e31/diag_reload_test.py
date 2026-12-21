# -*- coding: utf-8 -*-
"""E31 诊断 v3：reload 重置页面态后再测提交链（变因对照——同 fill/fire 器械，仅 reload 前置）。"""
import asyncio
import json
import sys
import time

import requests
import websockets

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

FILL = r"""(() => {
  const ta = document.querySelector('textarea');
  if (!ta) return { ok: false };
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, 'e31-diag-reload-' + Date.now());
  ta.dispatchEvent(new Event('input', { bubbles: true }));
  return { ok: true, v: ta.value.slice(0, 14) };
})()"""

FIRE = r"""(() => {
  const ta = document.querySelector('textarea');
  const enter = new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true });
  ta.dispatchEvent(enter);
  return { ok: true, at: Date.now() };
})()"""

OBS = r"""(async () => {
  const r = await window.api.blackbox.getSnapshot(); const rp = (r.snapshot || {}).rendererProbe || {};
  return { promptSubmit: rp.promptSubmit || null, messageCount: rp.messageCount, asOfMs: rp.asOfMs };
})()"""


async def ev(ws, expr):
    mid = int(time.time() * 1000) % 999999
    await ws.send(json.dumps({'id': mid, 'method': 'Runtime.evaluate',
                              'params': {'expression': expr, 'returnByValue': True, 'awaitPromise': True}}))
    while True:
        m = json.loads(await asyncio.wait_for(ws.recv(), 45))
        if m.get('id') == mid:
            det = m.get('result', {}).get('exceptionDetails')
            if det:
                return {'JS_ERR': json.dumps(det)[:200]}
            return m.get('result', {}).get('result', {}).get('value')


async def main():
    targets = requests.get('http://127.0.0.1:9333/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in targets if t.get('type') == 'page' and '5173' in t.get('url', ''))
    async with websockets.connect(ws_url, max_size=10 * 1024 * 1024) as ws:
        await ev(ws, "(() => { location.reload(); return 1; })()")
        await asyncio.sleep(8)
        ta = False
        for _ in range(25):
            if await ev(ws, "(() => !!document.querySelector('textarea'))()"):
                ta = True
                break
            await asyncio.sleep(1)
        print('textarea_ready:', ta)
        if not ta:
            print('body:', json.dumps(await ev(ws, "(() => (document.body.innerText||'').slice(0,150))()"), ensure_ascii=False))
            return
        await asyncio.sleep(2)  # 会话/消息恢复余量
        print('fill:', json.dumps(await ev(ws, FILL), ensure_ascii=False))
        await asyncio.sleep(0.6)
        print('fire:', json.dumps(await ev(ws, FIRE), ensure_ascii=False))
        for i in range(5):
            await asyncio.sleep(1.5)
            print(f'obs t+{(i+1)*1.5}s:', json.dumps(await ev(ws, OBS), ensure_ascii=False))


asyncio.run(main())
