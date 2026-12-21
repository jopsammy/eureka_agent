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
        async def js(expr):
            r = await cmd('Runtime.evaluate', {'expression': expr, 'returnByValue': True, 'awaitPromise': True})
            return r.get('result', {}).get('value')
        before = await js("JSON.stringify({origin:performance.timeOrigin,type:performance.getEntriesByType('navigation')[0]?.type||null})")
        await cmd('Page.reload', {'ignoreCache': True})
        await asyncio.sleep(8)
        after = await js("JSON.stringify({origin:performance.timeOrigin,type:performance.getEntriesByType('navigation')[0]?.type||null})")
        print(json.dumps({'before': json.loads(before), 'after': json.loads(after), 'origin_changed': json.loads(before)['origin'] != json.loads(after)['origin']}, ensure_ascii=False))

asyncio.run(main())
