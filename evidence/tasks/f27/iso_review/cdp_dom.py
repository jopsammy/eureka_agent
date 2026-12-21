import asyncio
import json
import sys
import urllib.request

import websockets

sys.stdout.reconfigure(encoding='utf-8', errors='replace')


async def main():
    pages = json.load(urllib.request.urlopen('http://127.0.0.1:9333/json/list'))
    page = [x for x in pages if x.get('type') == 'page' and x.get('url', '').startswith('http://127.0.0.1:5173')][0]
    async with websockets.connect(page['webSocketDebuggerUrl'], max_size=2**24) as ws:
        seq = 0

        async def cmd(method, params=None):
            nonlocal seq
            seq += 1
            await ws.send(json.dumps({'id': seq, 'method': method, 'params': params or {}}))
            while True:
                message = json.loads(await ws.recv())
                if message.get('id') == seq:
                    return message

        expr = r"""
(() => {
  const attrs = ['data-session-id','data-testid','data-cluster-tree-trigger','data-cluster-node','data-cluster-label'];
  const out = {};
  for (const a of attrs) {
    out[a] = [...document.querySelectorAll(`[${a}]`)].slice(0,40).map(el => ({tag:el.tagName, v:el.getAttribute(a), text:(el.textContent||'').trim().slice(0,80)}));
  }
  out.buttons = [...document.querySelectorAll('button')].slice(0,30).map(el => ({text:(el.textContent||'').trim().slice(0,60), aria:el.getAttribute('aria-label'), title:el.getAttribute('title')}));
  return JSON.stringify(out);
})()
"""
        result = await cmd('Runtime.evaluate', {'expression': expr, 'returnByValue': True})
        print(result['result']['result']['value'])


asyncio.run(main())
