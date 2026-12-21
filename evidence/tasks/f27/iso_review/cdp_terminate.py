import asyncio
import json
import sys
import urllib.request

import websockets

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
TARGET = 'session_1792593260396_i8u4ytwnr'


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

        expr = f"(() => {{ const b=document.querySelector('[data-cluster-action=\"terminate\"][data-cluster-action-target=\"{TARGET}\"]'); if(!b) return 'no-action'; b.click(); return 'clicked'; }})()"
        print(await cmd('Runtime.evaluate', {'expression': expr, 'returnByValue': True}))
        await asyncio.sleep(0.5)
        expr2 = "JSON.stringify({confirm:!!document.querySelector('[data-cluster-confirm]'),scope:document.querySelector('[data-cluster-scope=\"node\"]')?.getAttribute('aria-pressed'),body:document.body.innerText.slice(0,400)})"
        result = await cmd('Runtime.evaluate', {'expression': expr2, 'returnByValue': True})
        print(result['result']['result']['value'])
        expr3 = "(() => { const b=document.querySelector('[data-cluster-action-confirm]'); if(!b) return 'no-confirm'; b.click(); return 'confirmed'; })()"
        print(await cmd('Runtime.evaluate', {'expression': expr3, 'returnByValue': True}))
        await asyncio.sleep(4)
        expr4 = f"JSON.stringify({{notice:document.querySelector('[data-cluster-action-notice]')?.textContent,error:document.querySelector('[data-cluster-action-error]')?.textContent,bucket:document.querySelector('[data-cluster-node=\"{TARGET}\"]')?.getAttribute('data-cluster-bucket'),body:document.body.innerText.slice(0,300)}})"
        result = await cmd('Runtime.evaluate', {'expression': expr4, 'returnByValue': True})
        print(result['result']['result']['value'])


asyncio.run(main())
