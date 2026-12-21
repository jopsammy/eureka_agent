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

        await cmd('Runtime.evaluate', {'expression': "(() => { const b=[...document.querySelectorAll('button')].find(x=>(x.textContent||'').includes('选择模型')); if(b){b.click(); return 'clicked'} return 'notfound' })()", 'returnByValue': True})
        await asyncio.sleep(1)
        expr = r"""
(() => {
  const texts = [...document.querySelectorAll('body *')].filter(el => el.children.length === 0 && (el.textContent||'').trim()).slice(-80).map(el => ({tag:el.tagName, text:(el.textContent||'').trim().slice(0,80)}));
  const inputs=[...document.querySelectorAll('input,textarea,[contenteditable=true]')].map(el=>({tag:el.tagName,ph:el.getAttribute('placeholder'),text:(el.value||el.textContent||'').slice(0,60)}));
  return JSON.stringify({texts, inputs});
})()
"""
        result = await cmd('Runtime.evaluate', {'expression': expr, 'returnByValue': True})
        print(result['result']['result']['value'])


asyncio.run(main())
