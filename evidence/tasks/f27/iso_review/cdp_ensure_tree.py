import asyncio
import json
import urllib.request

import websockets


async def main():
    pages = json.load(urllib.request.urlopen('http://127.0.0.1:9333/json/list', timeout=5))
    page = [x for x in pages if x.get('type') == 'page' and x.get('url', '').startswith('http://127.0.0.1:5173')][0]
    async with websockets.connect(page['webSocketDebuggerUrl'], max_size=2**24) as ws:
        seq = 0

        async def cmd(method, params=None):
            nonlocal seq
            seq += 1
            await ws.send(json.dumps({'id': seq, 'method': method, 'params': params or {}}))
            while True:
                msg = json.loads(await ws.recv())
                if msg.get('id') == seq:
                    return msg

        expr = "(() => { const iso=document.querySelector('[data-cluster-iso]'); if (iso) return 'already-open'; const b=document.querySelector('[data-cluster-tree-trigger]'); if (!b) return 'no-trigger'; b.click(); return 'clicked'; })()"
        result = await cmd('Runtime.evaluate', {'expression': expr, 'returnByValue': True})
        print(result['result']['result']['value'])
        await asyncio.sleep(1)
        expr2 = "JSON.stringify({iso:!!document.querySelector('[data-cluster-iso]'),nodes:[...document.querySelectorAll('[data-cluster-node]')].map(x=>({id:x.getAttribute('data-cluster-node'),bucket:x.getAttribute('data-cluster-bucket'),depth:x.getAttribute('data-cluster-depth')})),body:document.body.innerText.slice(0,200)})"
        result = await cmd('Runtime.evaluate', {'expression': expr2, 'returnByValue': True})
        print(result['result']['result']['value'])


asyncio.run(main())
