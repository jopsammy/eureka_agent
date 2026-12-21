# -*- coding: utf-8 -*-
import asyncio, io, json, sys, urllib.request
import websockets

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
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
            if 'exceptionDetails' in r:
                print('EXC', json.dumps(r['exceptionDetails'], ensure_ascii=False)[:400])
            return r.get('result', {}).get('value')
        await js("document.querySelector('[data-scene-btn=\"current\"]')?.click()")
        await asyncio.sleep(1)
        rect = await js("""(() => {
          const n = document.querySelector('[data-cluster-node]');
          if (!n) return null;
          const b = n.getBBox ? n.getBBox() : null;
          const m = n.getScreenCTM ? n.getScreenCTM() : null;
          if (!b || !m) return null;
          const x = m.a * (b.x + b.width/2) + m.c * (b.y + b.height/2) + m.e;
          const y = m.b * (b.x + b.width/2) + m.d * (b.y + b.height/2) + m.f;
          return {x, y, b:{x:b.x,y:b.y,w:b.width,h:b.height}};
        })()""")
        print('root', rect)
        if rect:
            x, y = rect['x'], rect['y']
            await cmd('Input.dispatchMouseEvent', {'type': 'mouseMoved', 'x': x, 'y': y, 'button': 'none'})
            await asyncio.sleep(0.25)
            await cmd('Input.dispatchMouseEvent', {'type': 'mousePressed', 'x': x, 'y': y, 'button': 'left', 'clickCount': 1})
            await cmd('Input.dispatchMouseEvent', {'type': 'mouseReleased', 'x': x, 'y': y, 'button': 'left', 'clickCount': 1})
            await asyncio.sleep(0.6)
        print('card', await js("JSON.stringify({card:!!document.querySelector('[data-cluster-card]'), mode:document.querySelector('[data-cluster-page]')?.getAttribute('data-detail-mode')||document.querySelector('[data-cluster-panel-root]')?.getAttribute('data-detail-mode'), body:document.body.innerText.slice(-500)})"))
        await cmd('Page.captureScreenshot', {'format': 'png'})
        # screenshot via separate call not saved; use cdp_eval after

asyncio.run(main())
