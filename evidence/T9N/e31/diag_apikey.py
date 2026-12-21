# -*- coding: utf-8 -*-
"""E31 诊断：渲染层 store 当前 apiServer 配置（key/enabled/port）——比对注入前原值。"""
import asyncio
import json
import sys

import requests
import websockets

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

JS = r"""(() => {
  const st = window.store && window.store.getState ? window.store.getState() : null;
  const a = st && st.settings && st.settings.apiServer ? st.settings.apiServer : {};
  return { apiKey: a.apiKey || null, enabled: !!a.enabled, port: a.port || null,
           keyLooksBad: String(a.apiKey || '').startsWith('e31-invalid-key') };
})()"""


async def main():
    targets = requests.get('http://127.0.0.1:9333/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in targets if t.get('type') == 'page' and '5173' in t.get('url', ''))
    async with websockets.connect(ws_url, max_size=10 * 1024 * 1024) as ws:
        await ws.send(json.dumps({'id': 2001, 'method': 'Runtime.evaluate',
                                  'params': {'expression': JS, 'returnByValue': True}}))
        while True:
            m = json.loads(await asyncio.wait_for(ws.recv(), 30))
            if m.get('id') == 2001:
                print(json.dumps(m.get('result', {}).get('result', {}).get('value'), ensure_ascii=False, indent=1))
                return


asyncio.run(main())
