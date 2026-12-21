import asyncio
import base64
import json
import sys
import urllib.request

import websockets

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
OUT = r'D:\eureka_agent\test_reports\f27\iso_review\screenshots\live_tree_panel_after_terminate.png'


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

        await cmd('Page.enable')
        expression = r"""
(() => {
  const el = document.querySelector('[data-cluster-iso]');
  if (!el) return null;
  const r = el.getBoundingClientRect();
  return JSON.stringify({x:r.x,y:r.y,width:r.width,height:r.height,dpr:window.devicePixelRatio});
})()
"""
        result = await cmd('Runtime.evaluate', {'expression': expression, 'returnByValue': True})
        rect = json.loads(result['result']['result']['value'])
        print(rect)
        shot = await cmd('Page.captureScreenshot', {
            'format': 'png',
            'fromSurface': True,
            'clip': {'x': rect['x'], 'y': rect['y'], 'width': rect['width'], 'height': rect['height'], 'scale': 1}
        })
        data = shot['result']['data']
        with open(OUT, 'wb') as handle:
            handle.write(base64.b64decode(data))
        print('saved', OUT)


asyncio.run(main())
