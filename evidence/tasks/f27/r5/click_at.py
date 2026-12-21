# -*- coding: utf-8 -*-
import asyncio, io, json, sys, urllib.request
import websockets
CDP = 'http://127.0.0.1:9333'
X, Y = 567, 314
async def main():
    pages = json.load(urllib.request.urlopen(CDP + '/json/list'))
    page = [x for x in pages if x.get('type') == 'page' and x.get('url', '').startswith('http://127.0.0.1:5173')][0]
    async with websockets.connect(page['webSocketDebuggerUrl'], max_size=2**27) as ws:
        seq = 0
        async def cmd(method, params=None):
            nonlocal seq
            seq += 1
            await ws.send(json.dumps({'id': seq, 'method': method, 'params': params or {}}))
            while True:
                msg = json.loads(await ws.recv())
                if msg.get('id') == seq:
                    return msg.get('result', {})
        await cmd('Input.dispatchMouseEvent', {'type': 'mouseMoved', 'x': X, 'y': Y, 'button': 'none'})
        await asyncio.sleep(0.3)
        await cmd('Input.dispatchMouseEvent', {'type': 'mousePressed', 'x': X, 'y': Y, 'button': 'left', 'clickCount': 1})
        await cmd('Input.dispatchMouseEvent', {'type': 'mouseReleased', 'x': X, 'y': Y, 'button': 'left', 'clickCount': 1})
        await asyncio.sleep(0.8)
        r = await cmd('Runtime.evaluate', {'expression': "JSON.stringify({card:!!document.querySelector('[data-cluster-card]'), detail:document.querySelector('[data-cluster-card]')?.innerText.slice(0,500)})", 'returnByValue': True})
        print(r.get('result', {}).get('value'))
asyncio.run(main())
