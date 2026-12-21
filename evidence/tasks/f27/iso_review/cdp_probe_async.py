import asyncio
import json
import urllib.request

import websockets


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

        print(await cmd('Runtime.enable'))
        expr = "JSON.stringify({title:document.title,url:location.href,body:document.body.innerText.slice(0,500),cluster:document.querySelectorAll('[data-cluster-node]').length,trigger:document.querySelectorAll('[data-cluster-tree-trigger]').length})"
        result = await cmd('Runtime.evaluate', {'expression': expr, 'returnByValue': True})
        print(json.dumps(result, ensure_ascii=False)[:3000])


asyncio.run(main())
