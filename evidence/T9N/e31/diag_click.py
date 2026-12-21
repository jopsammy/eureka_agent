# -*- coding: utf-8 -*-
"""E31 诊断 v2：绕过 Enter——直接 click 发送按钮，看 promptSubmit 是否记录意图。"""
import asyncio
import json
import sys
import time

import requests
import websockets

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

FILL = r"""(() => {
  const ta = document.querySelector('textarea');
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, 'e31-diag-click-' + Date.now());
  ta.dispatchEvent(new Event('input', { bubbles: true }));
  // 定位 Inputbar 尾部按钮（SendMessageButton / PauseButton styled sc-*）
  const bar = ta.closest('.inputbar, [class*="inputbar"], form, div');
  const scope = bar || document;
  const cands = [...scope.querySelectorAll('button')].filter(b => /sc-/.test(b.className));
  const all = [...document.querySelectorAll('button')].filter(b => /sc-eoPBRc/.test(b.className));
  return { value: ta.value.slice(0, 16), scopeBtns: cands.length, scBtns: all.map(b => ({ d: b.disabled, html: (b.innerHTML || '').slice(0, 60) })) };
})()"""

CLICK_SEND = r"""(() => {
  const all = [...document.querySelectorAll('button')].filter(b => /sc-eoPBRc/.test(b.className) && !b.disabled);
  if (!all.length) return { ok: false, why: 'no enabled sc-button' };
  all[all.length - 1].click();
  return { ok: true, clicked: (all[all.length - 1].innerHTML || '').slice(0, 40), at: Date.now() };
})()"""

OBS = r"""(async () => {
  const r = await window.api.blackbox.getSnapshot(); const rp = (r.snapshot || {}).rendererProbe || {};
  return { promptSubmit: rp.promptSubmit || null, messageCount: rp.messageCount, asOfMs: rp.asOfMs, now: Date.now() };
})()"""


async def main():
    targets = requests.get('http://127.0.0.1:9333/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in targets if t.get('type') == 'page' and '5173' in t.get('url', ''))
    async with websockets.connect(ws_url, max_size=10 * 1024 * 1024) as ws:
        async def ev(expr):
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

        print('fill:', json.dumps(await ev(FILL), ensure_ascii=False, indent=1))
        await asyncio.sleep(0.6)
        print('click:', json.dumps(await ev(CLICK_SEND), ensure_ascii=False, indent=1))
        for i in range(5):
            await asyncio.sleep(1.5)
            print(f'obs t+{(i+1)*1.5}s:', json.dumps(await ev(OBS), ensure_ascii=False))


asyncio.run(main())
