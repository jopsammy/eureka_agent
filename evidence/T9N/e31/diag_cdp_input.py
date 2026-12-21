# -*- coding: utf-8 -*-
"""E31 诊断 v4：CDP Input 域真键盘事件（isTrusted=true）——insertText 填充 + keyDown Enter。"""
import asyncio
import json
import sys
import time

import requests
import websockets

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

OBS = r"""(async () => {
  const r = await window.api.blackbox.getSnapshot(); const rp = (r.snapshot || {}).rendererProbe || {};
  const ta = document.querySelector('textarea');
  return { promptSubmit: rp.promptSubmit || null, messageCount: rp.messageCount,
           taFocused: document.activeElement === ta, taValue: ta ? ta.value.slice(0, 14) : null };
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


async def cdp(ws, mid, method, params):
    await ws.send(json.dumps({'id': mid, 'method': method, 'params': params}))
    # 不等响应（事件型），靠后续 evaluate 判定


async def main():
    targets = requests.get('http://127.0.0.1:9333/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in targets if t.get('type') == 'page' and '5173' in t.get('url', ''))
    async with websockets.connect(ws_url, max_size=10 * 1024 * 1024) as ws:
        # ① 聚焦 textarea（真 focus——CDP 层）
        await ev(ws, "(() => { const ta = document.querySelector('textarea'); ta.focus(); return document.activeElement === ta; })()")
        # ② 真文本插入（触发原生 input → React onChange）
        await cdp(ws, 700001, 'Input.insertText', {'text': 'e31-cdp-real-Enter-probe'})
        await asyncio.sleep(0.8)
        print('after insert:', json.dumps(await ev(ws, OBS), ensure_ascii=False))
        # ③ 真 Enter keyDown（isTrusted=true → React handleKeyDown）
        await cdp(ws, 700002, 'Input.dispatchKeyEvent', {
            'type': 'keyDown', 'key': 'Enter', 'code': 'Enter',
            'windowsVirtualKeyCode': 13, 'nativeVirtualKeyCode': 13, 'text': '\r'})
        await asyncio.sleep(0.3)
        await cdp(ws, 700003, 'Input.dispatchKeyEvent', {
            'type': 'keyUp', 'key': 'Enter', 'code': 'Enter', 'windowsVirtualKeyCode': 13, 'nativeVirtualKeyCode': 13})
        for i in range(6):
            await asyncio.sleep(1.5)
            print(f'obs t+{(i+1)*1.5}s:', json.dumps(await ev(ws, OBS), ensure_ascii=False))


asyncio.run(main())
