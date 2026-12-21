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
  const shell = document.querySelector('[data-testid="agent-session-inputbar-shell"]');
  const root = document.querySelector('[data-cluster-node]');
  const inputs = [...document.querySelectorAll('textarea, input, [contenteditable="true"]')].map(el => ({tag:el.tagName, type:el.getAttribute('type'), ph:el.getAttribute('placeholder'), cls:el.className, ce:el.getAttribute('contenteditable'), text:(el.value||el.textContent||'').slice(0,80)}));
  return JSON.stringify({shell: shell ? shell.innerHTML.slice(0,3000) : null, root: root ? root.outerHTML.slice(0,1000) : null, inputs});
})()
"""
        result = await cmd('Runtime.evaluate', {'expression': expr, 'returnByValue': True})
        print(result['result']['result']['value'])


asyncio.run(main())
