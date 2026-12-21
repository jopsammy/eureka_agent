# -*- coding: utf-8 -*-
"""E31 通道 B 诊断：agents 页当前 DOM 态（hash/navbar/buttons/textarea）。"""
import asyncio
import json
import sys

import requests
import websockets

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIAG = r"""(() => {
  const btns = [...document.querySelectorAll('button')].map(b => ({
    t: (b.textContent || '').trim().slice(0, 12),
    d: b.disabled
  })).filter(x => x.t);
  return {
    href: location.href,
    navAgents: !!document.querySelector('.agent-navbar'),
    textarea: !!document.querySelector('textarea'),
    sessionInputbar: !!document.querySelector('[data-testid="agent-session-inputbar"], .inputbar'),
    btnSample: btns.slice(0, 24),
    bodyHead: (document.body.innerText || '').slice(0, 200).replace(/\n/g, '|')
  };
})()"""


async def main():
    targets = requests.get('http://127.0.0.1:9333/json/list', timeout=5).json()
    pages = [t for t in targets if t.get('type') == 'page']
    print('pages:', [(t.get('url', '')[:60], t.get('title', '')[:30]) for t in pages])
    ws_url = next(t['webSocketDebuggerUrl'] for t in pages if '5173' in t.get('url', ''))
    async with websockets.connect(ws_url, max_size=20 * 1024 * 1024) as ws:
        mid = 1001
        await ws.send(json.dumps({'id': mid, 'method': 'Runtime.evaluate',
                                  'params': {'expression': DIAG, 'returnByValue': True, 'awaitPromise': True}}))
        while True:
            m = json.loads(await asyncio.wait_for(ws.recv(), 60))
            if m.get('id') == mid:
                print(json.dumps(m.get('result', {}).get('result', {}).get('value'), ensure_ascii=False, indent=1))
                return


asyncio.run(main())
