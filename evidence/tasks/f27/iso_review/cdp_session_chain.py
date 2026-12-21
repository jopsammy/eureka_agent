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

        # Close overlays
        for _ in range(3):
            await cmd('Input.dispatchKeyEvent', {'type': 'keyDown', 'key': 'Escape', 'code': 'Escape', 'windowsVirtualKeyCode': 27})
            await cmd('Input.dispatchKeyEvent', {'type': 'keyUp', 'key': 'Escape', 'code': 'Escape', 'windowsVirtualKeyCode': 27})
        await asyncio.sleep(0.5)
        expression = r"""
(() => {
  const out = [];
  const spans = [...document.querySelectorAll('span')].filter(el => (el.textContent || '').trim() === 'eureka' && el.children.length === 0);
  for (const span of spans.slice(0, 12)) {
    let node = span;
    let clickable = null;
    for (let i = 0; i < 6 && node; i += 1) {
      if (node.getAttribute('role') === 'button' || node.tagName === 'BUTTON') { clickable = node; break; }
      node = node.parentElement;
    }
    out.push({ text: (span.parentElement?.textContent || '').trim().slice(0, 100), clickable: clickable ? clickable.outerHTML.slice(0, 200) : null });
  }
  return JSON.stringify(out);
})()
"""
        result = await cmd('Runtime.evaluate', {'expression': expression, 'returnByValue': True})
        print(result['result']['result']['value'])


asyncio.run(main())
