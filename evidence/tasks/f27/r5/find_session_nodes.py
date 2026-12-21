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
            return r.get('result', {}).get('value')
        count = await js("document.querySelectorAll('.sessions-tab .draggable-content').length")
        print('sessions', count)
        for i in range(count or 0):
            await js("document.querySelector('[data-cluster-tree-panel-close]')?.click()")
            await asyncio.sleep(0.3)
            await js(f"document.querySelectorAll('.sessions-tab .draggable-content')[{i}]?.click()")
            await asyncio.sleep(1.0)
            await js("document.querySelector('[data-cluster-tree-trigger]')?.click()")
            await asyncio.sleep(0.8)
            info = await js("""(() => JSON.stringify({
              panel: !!document.querySelector('[data-cluster-panel]'),
              total: document.querySelector('[data-cluster-iso-total]')?.getAttribute('data-cluster-iso-total') || null,
              nodes: document.querySelectorAll('[data-cluster-node]').length,
              gov: document.querySelector('[data-gov-dock-toggle]')?.getAttribute('data-gov-count') || null,
              text: document.querySelector('[data-cluster-panel]')?.innerText.slice(0, 80) || ''
            }))()""")
            print(i, info)
            if info and '"total":"0"' not in info and '"total":"1"' not in info and '"nodes":0' not in info:
                break

asyncio.run(main())
