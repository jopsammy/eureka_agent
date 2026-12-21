# -*- coding: utf-8 -*-
"""E31 诊断：提交链逐环节（fill 后 ta.value / 发送按钮 disabled / fire 后 messageCount+promptSubmit）。"""
import asyncio
import json
import sys
import time

import requests
import websockets

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

STEP1 = r"""(() => {
  const ta = document.querySelector('textarea');
  if (!ta) return { ta: false };
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, 'e31-diag-' + Date.now());
  ta.dispatchEvent(new Event('input', { bubbles: true }));
  // 找发送按钮：Inputbar 区内所有 button 的 disabled 态
  const btns = [...document.querySelectorAll('button')].map((b, i) => ({
    t: (b.textContent || '').trim().slice(0, 8), d: b.disabled, cls: (b.className || '').slice(0, 30)
  }));
  return { ta: true, value: ta.value.slice(0, 20), btns: btns.filter(x => x.t || x.cls).slice(-12),
           placeholder: (ta.placeholder || '').slice(0, 30),
           ancestor: ta.closest('[class]') ? ta.closest('[class]').className.slice(0, 60) : null };
})()"""

STEP2 = r"""(() => {
  const ta = document.querySelector('textarea');
  const enter = new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true });
  ta.dispatchEvent(enter);
  return { fired: true, at: Date.now() };
})()"""

STEP3 = r"""(async () => {
  const r = await window.api.blackbox.getSnapshot(); const s = r.snapshot; const rp = s.rendererProbe || {};
  return { messageCount: rp.messageCount, promptSubmit: rp.promptSubmit || null, asOfMs: rp.asOfMs, now: Date.now() };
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

        print('step1:', json.dumps(await ev(STEP1), ensure_ascii=False, indent=1))
        await asyncio.sleep(0.6)
        print('step2:', json.dumps(await ev(STEP2), ensure_ascii=False))
        for i in range(6):
            await asyncio.sleep(1.5)
            print(f'step3 t+{(i+1)*1.5}s:', json.dumps(await ev(STEP3), ensure_ascii=False))


asyncio.run(main())
