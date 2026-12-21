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

        for _ in range(3):
            await cmd('Input.dispatchKeyEvent', {'type': 'keyDown', 'key': 'Escape', 'code': 'Escape', 'windowsVirtualKeyCode': 27})
            await cmd('Input.dispatchKeyEvent', {'type': 'keyUp', 'key': 'Escape', 'code': 'Escape', 'windowsVirtualKeyCode': 27})
        await asyncio.sleep(0.5)

        results = []
        for index in range(12):
            expr = f"""
(() => {{
  const spans = [...document.querySelectorAll('span')].filter(el => (el.textContent || '').trim() === 'eureka' && el.children.length === 0);
  const span = spans[{index}];
  if (!span) return 'no-span';
  span.click();
  return 'clicked';
}})()
"""
            await cmd('Runtime.evaluate', {'expression': expr, 'returnByValue': True})
            await asyncio.sleep(0.5)
            expr2 = "JSON.stringify({root:document.querySelector('[data-cluster-node]')?.getAttribute('data-cluster-node'),missing:document.body.innerText.includes('会话映射缺失'),body:document.body.innerText.slice(0,120)})"
            result = await cmd('Runtime.evaluate', {'expression': expr2, 'returnByValue': True})
            value = result['result']['result'].get('value')
            results.append({'index': index, 'value': value})
        print(json.dumps(results, ensure_ascii=False, indent=2))


asyncio.run(main())
