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

        # Escape to close model picker, then click a '未命名' session row
        await cmd('Input.dispatchKeyEvent', {'type': 'keyDown', 'key': 'Escape', 'code': 'Escape', 'windowsVirtualKeyCode': 27})
        await cmd('Input.dispatchKeyEvent', {'type': 'keyUp', 'key': 'Escape', 'code': 'Escape', 'windowsVirtualKeyCode': 27})
        await asyncio.sleep(0.5)
        expr = r"""
(() => {
  const el = [...document.querySelectorAll('span,div')].find(x => (x.textContent||'').trim() === '未命名' && x.children.length === 0);
  if (!el) return 'notfound';
  el.click();
  return 'clicked';
})()
"""
        print(await cmd('Runtime.evaluate', {'expression': expr, 'returnByValue': True}))
        await asyncio.sleep(1)
        expr2 = "JSON.stringify({body:document.body.innerText.slice(0,700),nodes:[...document.querySelectorAll('[data-cluster-node]')].map(x=>x.getAttribute('data-cluster-node'))})"
        result = await cmd('Runtime.evaluate', {'expression': expr2, 'returnByValue': True})
        print(result['result']['result']['value'])


asyncio.run(main())
