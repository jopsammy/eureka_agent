# -*- coding: utf-8 -*-
"""勘察：消息发送后会话实际状态（定位 FAIL_NO_LINK_AFTER_AGENT 成因）。"""
import asyncio
import json
import sys
import time

import requests
import websockets

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
CDP = 'http://127.0.0.1:9333'

PROBE = r"""(() => {
  const shell = document.querySelector('[data-testid=agent-session-inputbar-shell]');
  const ta = shell && shell.querySelector('textarea');
  const items = document.querySelectorAll('.ant-collapse-item');
  let lastAssistant = null;
  const nodes = document.querySelectorAll('[data-testid=agent-session-message-list] > *, .session-messages > *');
  const text = (document.body.innerText || '');
  const tail = text.slice(-1500);
  return {
    path: location.pathname + location.hash,
    taValue: ta ? ta.value : null,
    collapseItems: items.length,
    bodyTail: tail,
    nodeCount: nodes.length,
    hasProbeMention: /e25b_reverify_probe/i.test(text)
  };
})()"""


async def main():
    targets = requests.get(f'{CDP}/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in targets if t.get('type') == 'page' and '5173' in t.get('url', ''))
    async with websockets.connect(ws_url, max_size=80 * 1024 * 1024) as ws:
        async def ev(expr, timeout=30):
            mid = int(time.time() * 1000) % 999999
            await ws.send(json.dumps({'id': mid, 'method': 'Runtime.evaluate',
                                      'params': {'expression': expr, 'returnByValue': True}}))
            while True:
                m = json.loads(await asyncio.wait_for(ws.recv(), timeout + 15))
                if m.get('id') == mid:
                    det = m.get('result', {}).get('exceptionDetails')
                    if det:
                        raise RuntimeError(json.dumps(det, ensure_ascii=False)[:300])
                    return m.get('result', {}).get('result', {}).get('value')
        r = await ev(PROBE)
        print(json.dumps(r, ensure_ascii=False, indent=2)[:4000])


asyncio.run(main())
