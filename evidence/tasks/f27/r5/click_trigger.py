# -*- coding: utf-8 -*-
import asyncio, json, urllib.request
import websockets
CDP = 'http://127.0.0.1:9333'

async def main():
    p = [x for x in json.load(urllib.request.urlopen(CDP + '/json/list')) if x.get('type') == 'page' and x.get('url', '').startswith('http://127.0.0.1:5173')][0]
    async with websockets.connect(p['webSocketDebuggerUrl'], max_size=2**27) as ws:
        seq = 0
        async def cmd(m, pa=None):
            nonlocal seq
            seq += 1
            await ws.send(json.dumps({'id': seq, 'method': m, 'params': pa or {}}))
            while True:
                r = json.loads(await ws.recv())
                if r.get('id') == seq:
                    return r.get('result', {})
        await cmd('Input.dispatchMouseEvent', {'type': 'mousePressed', 'x': 770, 'y': 66, 'button': 'left', 'clickCount': 1})
        await cmd('Input.dispatchMouseEvent', {'type': 'mouseReleased', 'x': 770, 'y': 66, 'button': 'left', 'clickCount': 1})
        await asyncio.sleep(1.5)
        r = await cmd('Runtime.evaluate', {'expression': "JSON.stringify({panel:!!document.querySelector('[data-cluster-panel-root]'), text:document.body.innerText.slice(0,80)})", 'returnByValue': True})
        print(r.get('result', {}).get('value'))

asyncio.run(main())
