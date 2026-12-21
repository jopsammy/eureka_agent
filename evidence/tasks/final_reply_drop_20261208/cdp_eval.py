import asyncio, json, urllib.request, sys
import websockets

async def main():
    targets = json.loads(urllib.request.urlopen('http://127.0.0.1:9333/json/list', timeout=5).read().decode('utf-8'))
    page = None
    for t in targets:
        if t.get('type') == 'page' and t.get('url', '').startswith('http://127.0.0.1:5173'):
            page = t; break
    if page is None:
        for t in targets:
            if t.get('type') == 'page':
                page = t; break
    if page is None:
        print('NO PAGE'); return
    ws_url = page['webSocketDebuggerUrl']
    expr = open(sys.argv[1], encoding='utf-8').read()
    async with websockets.connect(ws_url, max_size=50_000_000, open_timeout=10) as ws:
        await ws.send(json.dumps({'id': 1, 'method': 'Runtime.enable'}))
        # drain enable reply
        try:
            await asyncio.wait_for(ws.recv(), timeout=5)
        except asyncio.TimeoutError:
            pass
        await ws.send(json.dumps({'id': 2, 'method': 'Runtime.evaluate', 'params': {
            'expression': expr, 'returnByValue': True, 'awaitPromise': True, 'timeout': 15000
        }}))
        while True:
            msg = json.loads(await asyncio.wait_for(ws.recv(), timeout=20))
            if msg.get('id') == 2:
                print(json.dumps(msg.get('result', msg), ensure_ascii=False, indent=2))
                break

asyncio.run(main())
