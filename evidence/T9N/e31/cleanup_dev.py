# -*- coding: utf-8 -*-
"""E31 通道 B 收尾：清 textarea 残留草稿 + 终验 apiKey 干净（无 e31 坏键/Fetch 无残留）。"""
import asyncio
import json
import sys
import time

import requests
import websockets

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

CLEAN = r"""(() => {
  const ta = document.querySelector('textarea');
  if (ta && ta.value.startsWith('e31-')) {
    const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
    setter.call(ta, '');
    ta.dispatchEvent(new Event('input', { bubbles: true }));
  }
  const st = window.store.getState();
  return { apiKey: st.settings.apiServer.apiKey.slice(0, 8) + '…', enabled: st.settings.apiServer.enabled,
           taValue: ta ? ta.value : null };
})()"""


async def main():
    targets = requests.get('http://127.0.0.1:9333/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in targets if t.get('type') == 'page' and '5173' in t.get('url', ''))
    async with websockets.connect(ws_url, max_size=10 * 1024 * 1024) as ws:
        mid = 4001
        await ws.send(json.dumps({'id': mid, 'method': 'Runtime.evaluate',
                                  'params': {'expression': CLEAN, 'returnByValue': True}}))
        while True:
            m = json.loads(await asyncio.wait_for(ws.recv(), 30))
            if m.get('id') == mid:
                print(json.dumps(m.get('result', {}).get('result', {}).get('value'), ensure_ascii=False, indent=1))
                return


asyncio.run(main())
