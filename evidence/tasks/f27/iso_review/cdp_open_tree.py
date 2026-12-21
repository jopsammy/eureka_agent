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

        expr = "(() => { const b=document.querySelector('[data-cluster-tree-trigger]'); if(!b) return 'no-trigger'; b.click(); return 'clicked'; })()"
        print(await cmd('Runtime.evaluate', {'expression': expr, 'returnByValue': True}))
        await asyncio.sleep(1)
        expr2 = "JSON.stringify({nodes:[...document.querySelectorAll('[data-cluster-node]')].map(x=>({id:x.getAttribute('data-cluster-node'),bucket:x.getAttribute('data-cluster-bucket'),depth:x.getAttribute('data-cluster-depth')})),labels:[...document.querySelectorAll('[data-cluster-label]')].map(x=>({id:x.getAttribute('data-cluster-label'),text:(x.textContent||'').slice(0,50)})),trigger:document.querySelector('[data-cluster-tree-trigger]')?.getAttribute('data-cluster-tree-trigger'),body:document.body.innerText.slice(0,300)})"
        result = await cmd('Runtime.evaluate', {'expression': expr2, 'returnByValue': True})
        print(result['result']['result']['value'])


asyncio.run(main())
