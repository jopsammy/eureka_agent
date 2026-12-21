# -*- coding: utf-8 -*-
import asyncio, io, json, sys, urllib.request
import websockets
CDP = 'http://127.0.0.1:9333'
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
        async def js(expr):
            r = await cmd('Runtime.evaluate', {'expression': expr, 'returnByValue': True, 'awaitPromise': True})
            return r.get('result', {}).get('value')
        rect = await js("""(() => { const s=document.querySelector('[data-cluster-node] svg'); if(!s) return null; const r=s.getBoundingClientRect(); return {x:r.x+r.width/2,y:r.y+r.height/2}; })()""")
        print('rect', rect)
        if rect:
            x, y = rect['x'], rect['y']
            await cmd('Input.dispatchMouseEvent', {'type': 'mouseMoved', 'x': x, 'y': y, 'button': 'none'})
            await asyncio.sleep(0.2)
            await cmd('Input.dispatchMouseEvent', {'type': 'mousePressed', 'x': x, 'y': y, 'button': 'left', 'clickCount': 1})
            await cmd('Input.dispatchMouseEvent', {'type': 'mouseReleased', 'x': x, 'y': y, 'button': 'left', 'clickCount': 1})
            await asyncio.sleep(0.8)
        print(await js("JSON.stringify({card:!!document.querySelector('[data-cluster-card]'), mode:document.querySelector('[data-cluster-panel-root]')?.getAttribute('data-detail-mode'), safe:document.querySelector('[data-cluster-panel-root]')?.getAttribute('data-cluster-safe-right')})"))
asyncio.run(main())
